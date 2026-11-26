"""Teacher-only editing and opt-in auditions for the classroom registry."""

import asyncio
import base64
import json
import os
from typing import Literal
from urllib.parse import parse_qsl, urlsplit
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

from .avatar import AvatarSettings, start_lease, stop_lease
from .subject_teachers import SANDBOX_AVATAR_ID, TEACHERS, subject_teacher
from .workspace import TEACHER_ID, current_account, db

VOICES = tuple('Zephyr Puck Charon Kore Fenrir Leda Orus Aoede Callirrhoe Autonoe Enceladus '
               'Iapetus Umbriel Algieba Despina Erinome Algenib Rasalgethi Laomedeia Achernar '
               'Alnilam Schedar Gacrux Pulcherrima Achird Zubenelgenubi Vindemiatrix '
               'Sadachbia Sadaltager Sulafat'.split())
SAMPLES = {
    'English': 'Let’s try a small example. If we double both sides of an equation, the two sides stay equal.',
    'Hindi': 'चलिए एक छोटा उदाहरण लेते हैं। किसी समीकरण के दोनों पक्षों को दोगुना करने पर वे बराबर रहते हैं।',
    'Hinglish': 'चलो एक छोटा example लेते हैं। Equation की दोनों sides को double करें, तो वे बराबर रहती हैं।',
}
CATALOG_URL = 'https://api.liveavatar.com/v1/avatars'
AUDITION = 'teacher-studio'
_voice_in_flight = False


def studio_admin(account=Depends(current_account)):
    if os.getenv('LESSA_TEACHER_STUDIO', '').lower() != 'true' or account['id'] != TEACHER_ID:
        raise HTTPException(403, 'Teacher Studio requires an authorized teacher account and an enabled server.')
    return account


router = APIRouter(prefix='/api/teacher-studio', dependencies=[Depends(studio_admin)])


def _key():
    return os.getenv('LIVEAVATAR_API_KEY', '').strip()


class ProfileEdit(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    revision: int = Field(ge=0)
    name: str = Field(min_length=1, max_length=70)
    introduction: str = Field(max_length=300)
    visual_identity: str = Field(max_length=180)
    personality: str = Field(min_length=1, max_length=220)
    teaching_style: str = Field(min_length=1, max_length=300)
    languages: list[Literal['English', 'Hindi', 'Hinglish']] = Field(min_length=1, max_length=3)
    voice: str
    candidate_avatar: UUID | None = None
    profile_image: str | None = None
    approve_pair: StrictBool = False

    @field_validator('voice')
    @classmethod
    def supported_voice(cls, value):
        if value not in VOICES:
            raise ValueError('Choose a supported Gemini Live voice')
        return value

    @field_validator('profile_image')
    @classmethod
    def valid_image(cls, value):
        if value and not _media_url(value):
            raise ValueError('Use an HTTPS image URL')
        return value or None


def _profile(teacher):
    approved = teacher.approved_avatar()
    return {**teacher.public(),
            'profile_image': teacher.profile_image,
            'candidate_avatar': teacher.candidate_avatar or (str(approved) if approved else None),
            'pairing_approved': approved is not None}


@router.get('')
def studio():
    with db() as conn:
        profiles = [_profile(subject_teacher(conn, subject)) for subject in TEACHERS]
    return {'teachers': profiles, 'voices': VOICES, 'samples': SAMPLES,
            'avatar_configured': bool(_key()), 'voice_configured': bool(os.getenv('GEMINI_API_KEY'))}


def _media_url(value):
    if isinstance(value, str) and value.startswith('https://') and len(value) <= 2048:
        try:
            url = urlsplit(value)
            if url.hostname and not url.username and not url.password:
                return value
        except ValueError:
            pass
    return None


async def _catalog():
    candidates = [{
        'id': str(SANDBOX_AVATAR_ID), 'name': 'Wayne', 'kind': 'sandbox',
        'availability': 'sandbox only' if _key() else 'unavailable', 'available': bool(_key()),
    }]
    if not _key():
        return candidates, ['LiveAvatar is missing its server credential.']
    problems = []
    async with httpx.AsyncClient(timeout=5) as client:
        for suffix, kind in (('', 'custom'), ('/public', 'preset')):
            url = CATALOG_URL + suffix
            params = {'page_size': 100}
            try:
                for _ in range(5):
                    result = await client.get(url, headers={'X-API-KEY': _key()}, params=params)
                    result.raise_for_status()
                    data = result.json()['data']
                    for item in data['results']:
                        try:
                            avatar_id = UUID(item['id'])
                        except (TypeError, ValueError, KeyError):
                            continue
                        if avatar_id == SANDBOX_AVATAR_ID:
                            continue
                        status = str(item.get('status') or '').upper()
                        available = not item.get('is_expired') and status in ('READY', 'COMPLETED', 'ACTIVE')
                        candidates.append({
                            'id': str(avatar_id), 'name': str(item.get('name') or 'Unnamed')[:100],
                            'kind': kind, 'available': available,
                            'availability': 'listed' if available else (status or 'unavailable').lower(),
                            'preview_url': _media_url(item.get('preview_url')),
                            'thumbnail': _media_url(item.get('thumbnail_url')) or (
                                _media_url(item.get('preview_url'))
                                if isinstance(item.get('preview_url'), str) and
                                item['preview_url'].split('?', 1)[0].lower().endswith(
                                    ('.jpg', '.jpeg', '.png', '.webp')
                                ) else None
                            ),
                        })
                    if not data.get('next'):
                        break
                    # Credentials only ever go to the original documented endpoint.
                    params = dict(parse_qsl(urlsplit(data['next']).query))
                    if not params:
                        break
                else:
                    problems.append(f'{kind.title()} catalog was truncated after five pages.')
            except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
                problems.append(f'{kind.title()} catalog could not be loaded.')
    return list({item['id']: item for item in reversed(candidates)}.values())[::-1], problems


@router.get('/avatars')
async def avatars():
    candidates, problems = await _catalog()
    return {'candidates': candidates, 'problems': problems}


async def _available_candidate(avatar_id):
    if avatar_id == SANDBOX_AVATAR_ID and _key():
        return {'id': str(avatar_id), 'kind': 'sandbox'}
    candidates, _ = await _catalog()
    candidate = next((item for item in candidates if item['id'] == str(avatar_id) and item['available']), None)
    if candidate is None:
        raise HTTPException(409, 'This avatar is unavailable in the current provider catalog.')
    return candidate


@router.put('/teachers/{subject_id}')
async def edit_teacher(subject_id: str, edit: ProfileEdit):
    if subject_id not in TEACHERS:
        raise HTTPException(404, 'Unknown subject.')
    if edit.candidate_avatar == SANDBOX_AVATAR_ID:
        raise HTTPException(422, 'The sandbox avatar cannot be assigned to a teacher.')
    if edit.approve_pair and edit.candidate_avatar is None:
        raise HTTPException(422, 'Choose a candidate before approving a pairing.')
    checked = await _available_candidate(edit.candidate_avatar) if edit.approve_pair else None
    with db() as conn:
        current = subject_teacher(conn, subject_id)
        if current.revision != edit.revision:
            raise HTTPException(409, 'The teacher changed. Reload the Studio before saving.')
        old_avatar = current.approved_avatar()
        same_pair = old_avatar is not None and old_avatar == edit.candidate_avatar and current.voice == edit.voice
        if edit.candidate_avatar and str(edit.candidate_avatar) != _profile(current)['candidate_avatar'] and not checked:
            # Verify new pending candidates without holding a database transaction.
            needs_verification = True
        else:
            needs_verification = False
    if needs_verification:
        checked = await _available_candidate(edit.candidate_avatar)
    profile = edit.model_dump(mode='json', exclude={'revision', 'approve_pair'})
    profile['pairing_approved'] = edit.approve_pair or same_pair
    if not profile['profile_image'] and profile['pairing_approved'] and checked:
        profile['profile_image'] = checked.get('thumbnail')
    with db() as conn:
        saved = conn.execute('''
            INSERT INTO teacher_profiles(subject_id,profile,revision) VALUES (?,?,?)
            ON CONFLICT(subject_id) DO UPDATE SET profile=excluded.profile,revision=excluded.revision
            WHERE teacher_profiles.revision=?
        ''', (subject_id, json.dumps(profile), edit.revision + 1, edit.revision))
        if saved.rowcount != 1:
            raise HTTPException(409, 'The teacher changed. Reload the Studio before saving.')
        return _profile(subject_teacher(conn, subject_id))


class VoiceAudition(BaseModel):
    voice: str
    language: Literal['English', 'Hindi', 'Hinglish']
    authorize_cost: StrictBool = False


@router.post('/voice-audition')
async def voice_audition(body: VoiceAudition, response: Response):
    from google import genai

    if body.voice not in VOICES or not body.authorize_cost:
        raise HTTPException(422, 'Choose a supported voice and authorize the Gemini audition.')
    key = os.getenv('GEMINI_API_KEY')
    if not key:
        raise HTTPException(409, 'Gemini Live is missing its server credential.')
    global _voice_in_flight
    if _voice_in_flight:
        raise HTTPException(409, 'A voice audition is already running.')
    _voice_in_flight = True
    client = None
    try:
        client = genai.Client(api_key=key, http_options={'api_version': 'v1beta'})
        pcm = bytearray()
        config = {
            'response_modalities': ['AUDIO'],
            'speech_config': {'voice_config': {'prebuilt_voice_config': {'voice_name': body.voice}}},
            'system_instruction': 'You are recording a short teacher voice sample. Read only the requested sentence.',
        }
        async with asyncio.timeout(23):
            async with client.aio.live.connect(model=os.getenv('GEMINI_MODEL', 'gemini-3.8-live'), config=config) as live:
                await live.send_realtime_input(text=f'Read exactly this sentence aloud: {SAMPLES[body.language]}')
                async for event in live.receive():
                    if event.data:
                        pcm.extend(event.data[: 480000 - len(pcm)])
                    if len(pcm) >= 480000:
                        break
        if not pcm:
            raise ValueError('No sample audio')
    except Exception:
        raise HTTPException(422, 'Gemini Live did not return a voice sample. Check the server model and credentials.') from None
    finally:
        _voice_in_flight = False
        if client is not None:
            await client.aio.aclose()
    response.headers['Cache-Control'] = 'no-store'
    return {'pcm': base64.b64encode(pcm).decode('ascii'), 'voice': body.voice, 'language': body.language}


class AvatarAudition(BaseModel):
    avatar_id: UUID
    authorize_cost: StrictBool = False


@router.post('/avatar-audition')
async def avatar_audition(body: AvatarAudition, response: Response, account=Depends(studio_admin)):
    sandbox = body.avatar_id == SANDBOX_AVATAR_ID
    if not sandbox and not body.authorize_cost:
        raise HTTPException(422, 'Authorize LiveAvatar credits for this audition.')
    await _available_candidate(body.avatar_id)
    return await start_lease(account['id'], AUDITION,
                             AvatarSettings(_key(), body.avatar_id, sandbox, limit=60), response)


@router.delete('/avatar-audition/{session_id}', status_code=204)
async def end_audition(session_id: UUID, account=Depends(studio_admin)):
    return await stop_lease(account['id'], AUDITION, session_id)
