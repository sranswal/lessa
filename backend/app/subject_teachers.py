"""Stable classroom identities and operator-approved video pairings."""

import os
from dataclasses import asdict, dataclass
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

    def approved_avatar(self):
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
        return {**asdict(self), 'avatar_id': str(avatar) if avatar else None, 'video_mode': mode}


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
