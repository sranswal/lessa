from uuid import uuid4

from fastapi.testclient import TestClient

from app import teacher_studio
from app.main import app
from app.workspace import TEACHER_EMAIL
from test_workspace import database, headers, sign_in


def test_studio_permissions_and_persistent_pairing(database, monkeypatch):
    monkeypatch.setenv('LESSA_TEACHER_PASSWORD', 'local-teacher-test')
    monkeypatch.setenv('LESSA_TEACHER_STUDIO', 'true')
    avatar_id = str(uuid4())

    async def catalog():
        return [{'id': avatar_id, 'kind': 'preset', 'available': True}], []

    monkeypatch.setattr(teacher_studio, '_catalog', catalog)
    with TestClient(app) as client:
        student = headers(sign_in(client))
        login = client.post('/api/demo/sign-in', json={
            'email': TEACHER_EMAIL, 'password': 'local-teacher-test',
        })
        admin = headers(login.json()['token'])
        path = '/api/teacher-studio'
        assert client.get(path).status_code == 401
        assert client.get(path, headers=student).status_code == 403
        assert client.get(path + '/avatars', headers=student).status_code == 403
        assert client.get(path + '/avatars', headers=admin).json()['candidates'][0]['id'] == avatar_id
        profile = client.get(path, headers=admin).json()['teachers'][0]
        assert profile['subject_id'] == 'math'

        edit = {
            'revision': 0, 'name': 'Maya Studio', 'introduction': 'Let’s draw it.',
            'visual_identity': 'Seated framing', 'personality': 'Patient',
            'teaching_style': 'Build from small examples.', 'languages': ['Hindi', 'English'],
            'voice': 'Kore', 'candidate_avatar': avatar_id, 'approve_pair': False,
            'profile_image': 'https://example.test/portrait.png',
        }
        update = path + '/teachers/math'
        assert client.put(update, headers=student, json=edit).status_code == 403
        assert client.put(update, headers=admin, json={
            **edit, 'candidate_avatar': str(teacher_studio.SANDBOX_AVATAR_ID),
        }).status_code == 422
        pending = client.put(update, headers=admin, json=edit).json()
        assert pending['pairing_approved'] is False
        assert pending['avatar_id'] is None
        assert client.put(update, headers=admin, json=edit).status_code == 409
        approved = client.put(update, headers=admin, json={
            **edit, 'revision': pending['revision'], 'approve_pair': True,
        }).json()
        assert approved['avatar_id'] == avatar_id
        assert approved['pairing_approved'] is True
        changed = client.put(update, headers=admin, json={
            **edit, 'revision': approved['revision'], 'voice': 'Aoede',
        }).json()
        assert changed['pairing_approved'] is False
        assert changed['avatar_id'] is None

        catalog_rows = client.get('/api/catalog', headers=student).json()
        math = next(subject['teacher'] for subject in catalog_rows if subject['id'] == 'math')
        program = next(subject['teacher'] for subject in catalog_rows if subject['id'] == 'programming')
        assert (math['id'], math['name'], math['voice']) == ('maya-math', 'Maya Studio', 'Aoede')
        assert (program['id'], program['voice']) == ('dev-programming', 'Puck')
        assert 'candidate_avatar' not in math
        assert math['profile_image'] is None

        assert client.post(path + '/voice-audition', headers=admin, json={
            'voice': 'Kore', 'language': 'Hindi',
        }).status_code == 422
        assert client.post(path + '/avatar-audition', headers=admin, json={
            'avatar_id': avatar_id,
        }).status_code == 422
        monkeypatch.setenv('LESSA_TEACHER_STUDIO', 'false')
        assert client.get(path, headers=admin).status_code == 403
