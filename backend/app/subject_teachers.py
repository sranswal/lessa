"""Stable classroom identities and operator-approved video pairings."""

import os
import json
from dataclasses import asdict, dataclass, replace
from uuid import UUID

SANDBOX_AVATAR_ID = UUID('dd73ea75-1218-4ef3-92ce-606d5f7fbc0a')


@dataclass(frozen=True)
class SubjectTeacher:
    id: str
    subject_id: str
    subject: str
    name: str
    voice: str
    personality: str
    teaching_style: str
    languages: tuple[str, ...] = ('English', 'Hindi', 'Hinglish')
    avatar_provider: str = 'liveavatar'
    fallback: str = 'voice'
    presentation: str = 'whiteboard-led'
    introduction: str = ''
    visual_identity: str = ''
    profile_image: str | None = None
    candidate_avatar: str | None = None
    pairing_approved: bool = False
    revision: int = 0

    def approved_avatar(self):
        if self.revision:
            return UUID(self.candidate_avatar) if self.pairing_approved else None
        value = os.getenv(f'LESSA_AVATAR_PAIR_{self.subject_id.upper()}', '')
        avatar, _, voice = value.strip().partition(':')
        if voice != self.voice:
            return None
        try:
            avatar_id = UUID(avatar)
        except ValueError:
            return None
        return avatar_id if avatar_id != SANDBOX_AVATAR_ID else None

    def public(self):
        avatar = self.approved_avatar()
        mode = 'voice'
        if (os.getenv('DEMO_MODE', 'true').lower() != 'true'
                and os.getenv('LIVEAVATAR_API_KEY', '').strip()):
            sandbox = os.getenv('LIVEAVATAR_SANDBOX', 'true').strip().lower()
            if sandbox == 'true':
                mode = 'sandbox'
            elif sandbox == 'false' and avatar:
                mode = 'approved'
        result = asdict(self)
        result.pop('candidate_avatar')
        result.pop('pairing_approved')
        if self.candidate_avatar and not self.pairing_approved:
            result['profile_image'] = None
        return {**result, 'avatar_id': str(avatar) if avatar else None, 'video_mode': mode}


TEACHERS = {teacher.subject_id: teacher for teacher in (
    SubjectTeacher('maya-math', 'math', 'Mathematics', 'Maya Rao', 'Kore',
                   'Patient and precise', 'Build equations from concrete examples.'),
    SubjectTeacher('arjun-physics', 'physics', 'Physics', 'Arjun Mehta', 'Charon',
                   'Curious and measured', 'Start with physical intuition and sketch the forces.'),
    SubjectTeacher('leena-chemistry', 'chemistry', 'Chemistry', 'Leena Shah', 'Aoede',
                   'Observant and encouraging', 'Connect visible changes to molecular models.'),
    SubjectTeacher('dev-programming', 'programming', 'Programming', 'Dev Sen', 'Puck',
                   'Practical and playful', 'Trace small examples before generalizing.'),
)}


def scope_topic(subject_id):
    # Storage anchors satisfy the legacy thread foreign key outside the curriculum graph.
    return f'open-{subject_id}'


def subject_teacher(conn, subject_id):
    teacher = TEACHERS[subject_id]
    row = conn.execute('SELECT profile,revision FROM teacher_profiles WHERE subject_id=?',
                       (subject_id,)).fetchone()
    return replace(teacher, **json.loads(row['profile']), revision=row['revision']) if row else teacher
