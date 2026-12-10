"""Server-side credentials and bounded LiveAvatar session ownership."""

import asyncio
import os
from dataclasses import dataclass
from time import monotonic
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Response

from .workspace import current_student, db, owned_thread
from .subject_teachers import SANDBOX_AVATAR_ID, subject_teacher
from .runtime_policy import scripted_teaching

router = APIRouter(prefix='/api')
API = 'https://api.liveavatar.com/v1/sessions'
MAX_SECONDS = 600


@dataclass(frozen=True)
class AvatarSettings:
    key: str
    avatar_id: UUID
    sandbox: bool
    limit: int | None = None

    @property
    def duration(self) -> int:
        return self.limit or (60 if self.sandbox else MAX_SECONDS)


@dataclass
class Lease:
    thread_id: str
    expires: float
    session_id: UUID | None = None


_leases: dict[str, Lease] = {}


def _settings(teacher) -> AvatarSettings | None:
    if os.getenv('DEMO_MODE', 'true').lower() == 'true':
        return None
    key = os.getenv('LIVEAVATAR_API_KEY', '').strip()
    if not key:
        return None
    mode = os.getenv('LIVEAVATAR_SANDBOX', 'true').strip().lower()
    if mode == 'true':
        return AvatarSettings(key, SANDBOX_AVATAR_ID, sandbox=True)
    if mode != 'false':
        raise HTTPException(503, 'Teacher video mode is misconfigured.')
    avatar_id = teacher.approved_avatar()
    if avatar_id is None:
        return None
    return AvatarSettings(key, avatar_id, sandbox=False)


async def _post(client, action, headers, body=None):
    response = await client.post(f'{API}/{action}', headers=headers, json=body)
    response.raise_for_status()
    document = response.json()
    if document.get('code') not in (100, 1000):
        raise ValueError('Avatar provider rejected the operation')
    return document.get('data')


async def _stop(client, key, session_id):
    await _post(client, 'stop', {'X-API-KEY': key}, {'session_id': str(session_id)})


async def close_avatar_sessions():
    key = os.getenv('LIVEAVATAR_API_KEY', '').strip()
    sessions = [lease.session_id for lease in _leases.values() if lease.session_id]
    _leases.clear()
    if key and sessions:
        async with httpx.AsyncClient(timeout=3) as client:
            await asyncio.gather(
                *(_stop(client, key, session) for session in sessions),
                return_exceptions=True,
            )


@router.post('/threads/{thread_id}/avatar')
async def start_avatar(thread_id: str, response: Response, revision: int | None = None,
                       student=Depends(current_student)):
    if student.get('managed') and scripted_teaching(True):
        raise HTTPException(404, 'Live teacher video is unavailable in the pilot.')
    with db() as conn:
        thread = owned_thread(conn, student['id'], thread_id)
        teacher = subject_teacher(conn, thread['subject_id'])
    if thread['archived_at']:
        raise HTTPException(409, 'Restore the class before starting video.')
    if revision is not None and teacher.revision != revision:
        raise HTTPException(409, 'Teacher configuration changed. Reopen the class to use the updated pairing.')
    settings = _settings(teacher)
    if settings is None:
        raise HTTPException(404, 'Live teacher video is unavailable on this server.')
    return await start_lease(student['id'], thread_id, settings, response)


async def start_lease(owner, thread_id, settings, response):
    key = settings.key
    if (previous := _leases.get(owner)) and previous.expires > monotonic():
        raise HTTPException(409, 'A teacher video session is already active. End it before retrying.')
    duration = settings.duration
    lease = _leases[owner] = Lease(thread_id, monotonic() + duration + 30)
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            try:
                token = await _post(client, 'token', {'X-API-KEY': key}, {
                    'mode': 'LITE',
                    'avatar_id': str(settings.avatar_id),
                    'is_sandbox': settings.sandbox,
                    'max_session_duration': duration,
                })
                lease.session_id = UUID(token['session_id'])
                media = await _post(client, 'start', {'Authorization': f"Bearer {token['session_token']}"})
                if UUID(media['session_id']) != lease.session_id:
                    raise ValueError('Unexpected avatar session')
                for field in ('livekit_url', 'ws_url'):
                    if not media[field].startswith('wss://'):
                        raise ValueError('Expected a secure media connection')
                if not isinstance(media['livekit_client_token'], str) or not media['livekit_client_token']:
                    raise ValueError('Missing room token')
            except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError, asyncio.CancelledError):
                if lease.session_id is not None:
                    try:
                        await _stop(client, key, lease.session_id)
                    except (httpx.HTTPError, ValueError, AttributeError):
                        # Keep the lease until the provider duration limit if stop fails.
                        raise HTTPException(502, 'Teacher video failed to start. Retry after the session expires.') from None
                if _leases.get(owner) is lease:
                    _leases.pop(owner)
                raise
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(502, 'Could not start teacher video.') from None
    response.headers['Cache-Control'] = 'no-store'
    return {**{field: media[field] for field in ('session_id', 'livekit_url', 'livekit_client_token', 'ws_url')},
            'sandbox': settings.sandbox, 'duration_seconds': duration}


@router.delete('/threads/{thread_id}/avatar/{session_id}', status_code=204)
async def stop_avatar(thread_id: str, session_id: UUID, student=Depends(current_student)):
    return await stop_lease(student['id'], thread_id, session_id)


async def stop_lease(owner, thread_id, session_id):
    lease = _leases.get(owner)
    if lease is None or lease.thread_id != thread_id or lease.session_id != session_id:
        return Response(status_code=204)
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            await _stop(client, os.environ['LIVEAVATAR_API_KEY'].strip(), session_id)
    except (httpx.HTTPError, ValueError, AttributeError, KeyError):
        raise HTTPException(502, 'The video session could not be closed immediately.') from None
    if _leases.get(owner) is lease:
        _leases.pop(owner)
    return Response(status_code=204)
