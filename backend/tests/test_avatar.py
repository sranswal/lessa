from uuid import uuid4
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import avatar
from app.main import app
from app.subject_teachers import TEACHERS
from test_workspace import database, headers, sign_in


def test_avatar_unavailable_is_authenticated_and_does_not_contact_vendor(database, monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.delenv('LIVEAVATAR_API_KEY', raising=False)
    with TestClient(app) as client:
        auth = headers(sign_in(client))
        thread = client.post('/api/threads', headers=auth, json={'topic_id': 'pythagoras'}).json()['id']
        path = f'/api/threads/{thread}/avatar'
        assert client.post(path).status_code == 401
        assert client.post(path, headers=auth).status_code == 404


def test_sandbox_defaults_to_designated_avatar_without_configured_id(monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.setenv('LIVEAVATAR_API_KEY', 'test-api-key')
    monkeypatch.delenv('LIVEAVATAR_SANDBOX', raising=False)
    monkeypatch.delenv('LIVEAVATAR_AVATAR_ID', raising=False)
    assert avatar._settings(TEACHERS['math']) == avatar.AvatarSettings(
        'test-api-key', avatar.SANDBOX_AVATAR_ID, sandbox=True,
    )


@pytest.mark.parametrize('sandbox', [True, False])
def test_lite_session_keeps_management_secrets_server_side_and_releases_lease(database, monkeypatch, sandbox):
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.setenv('LIVEAVATAR_API_KEY', 'test-api-key')
    production_avatar = str(uuid4())
    monkeypatch.setenv('LESSA_AVATAR_PAIR_MATH', f'{production_avatar}:Kore')
    monkeypatch.setenv('LIVEAVATAR_SANDBOX', str(sandbox).lower())
    monkeypatch.setattr(avatar, '_leases', {})
    session = str(uuid4())
    calls = []
    real_client = httpx.AsyncClient

    def vendor(request):
        action = request.url.path.rsplit('/', 1)[-1]
        calls.append(action)
        if action == 'token':
            assert request.headers['X-API-KEY'] == 'test-api-key'
            assert json.loads(request.content) == {
                'mode': 'LITE',
                'avatar_id': str(avatar.SANDBOX_AVATAR_ID) if sandbox else production_avatar,
                'is_sandbox': sandbox,
                'max_session_duration': 60 if sandbox else avatar.MAX_SECONDS,
            }
            data = {'session_id': session, 'session_token': 'private-session-token'}
        elif action == 'start':
            assert request.headers['Authorization'] == 'Bearer private-session-token'
            data = {'session_id': session, 'livekit_url': 'wss://room.example.test',
                    'livekit_client_token': 'viewer-token', 'ws_url': 'wss://avatar.example.test',
                    'livekit_agent_token': 'private-agent-token'}
        else:
            assert session.encode() in request.content
            data = None
        return httpx.Response(200, json={'code': 1000 if sandbox else 100, 'data': data})

    transport = httpx.MockTransport(vendor)
    monkeypatch.setattr(avatar.httpx, 'AsyncClient', lambda **kwargs: real_client(transport=transport, **kwargs))
    with TestClient(app) as client:
        auth = headers(sign_in(client))
        thread = client.post('/api/threads', headers=auth, json={'topic_id': 'pythagoras'}).json()['id']
        path = f'/api/threads/{thread}/avatar'
        started = client.post(path, headers=auth)
        assert started.status_code == 200
        assert set(started.json()) == {
            'session_id', 'livekit_url', 'livekit_client_token', 'ws_url', 'sandbox', 'duration_seconds'
        }
        assert started.json()['sandbox'] is sandbox
        assert started.headers['cache-control'] == 'no-store'
        assert client.post(path, headers=auth).status_code == 409
        assert client.delete(f'{path}/{uuid4()}', headers=auth).status_code == 204
        assert calls == ['token', 'start']
        assert client.delete(f'{path}/{session}', headers=auth).status_code == 204
        assert calls == ['token', 'start', 'stop']
        assert client.post(path, headers=auth).status_code == 200
        assert client.delete(f'{path}/{session}', headers=auth).status_code == 204


@pytest.mark.parametrize(('mode', 'avatar_id'), [
    ('false', ''),
    ('false', 'invalid-id'),
    ('false', str(avatar.SANDBOX_AVATAR_ID)),
    ('fales', str(uuid4())),
])
def test_invalid_live_configuration_stops_before_vendor_call(database, monkeypatch, mode, avatar_id):
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.setenv('LIVEAVATAR_API_KEY', 'test-api-key')
    monkeypatch.setenv('LESSA_AVATAR_PAIR_MATH', f'{avatar_id}:Kore')
    monkeypatch.setenv('LIVEAVATAR_SANDBOX', mode)

    def unexpected_client(**kwargs):
        pytest.fail('Invalid settings must not issue a vendor request')

    monkeypatch.setattr(avatar.httpx, 'AsyncClient', unexpected_client)
    with TestClient(app) as client:
        auth = headers(sign_in(client))
        thread = client.post('/api/threads', headers=auth, json={'topic_id': 'pythagoras'}).json()['id']
        assert client.post(f'/api/threads/{thread}/avatar', headers=auth).status_code == (
            404 if mode == 'false' else 503
        )
