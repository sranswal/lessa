import os

import httpx
import pytest
from starlette.websockets import WebSocketDisconnect

from app import avatar, main
from pilot import configure
from test_pilot import pilot_settings
from test_identity import isolated, enroll, classroom, HEADERS, LOCAL_ORIGIN


def enable_live(monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.setenv('LESSA_MANAGED_LIVE', 'true')
    monkeypatch.setenv('GEMINI_API_KEY', 'synthetic-gemini')
    monkeypatch.setenv('LIVEAVATAR_API_KEY', 'synthetic-avatar')
    monkeypatch.setenv('LIVEAVATAR_SANDBOX', 'true')


def test_live_launcher_preserves_release_security(pilot_settings, monkeypatch):
    enable_live(monkeypatch)
    assert configure(live=True) == 'pilot.fixture.test'
    assert os.environ['DEMO_MODE'] == 'false'
    assert os.environ['LESSA_MANAGED_LIVE'] == 'true'
    assert os.environ['LESSA_MANAGED_AUTH'] == 'true'
    assert os.environ['LESSA_POSTGRES_REQUIRE_VERIFY_FULL'] == 'true'
    assert os.environ['LESSA_POSTGRES_RUNTIME_ROLE'] == 'lessa_runtime'
    assert os.environ['LESSA_POSTGRES_MIGRATE'] == 'false'
    assert os.environ['LESSA_ALLOW_LEGACY_WS'] == 'false'
    assert os.environ['LESSA_TEACHER_STUDIO'] == 'false'


@pytest.mark.parametrize(('key', 'value', 'message'), [
    ('GEMINI_API_KEY', ' ', 'GEMINI_API_KEY'),
    ('LIVEAVATAR_API_KEY', '', 'LIVEAVATAR_API_KEY'),
    ('LIVEAVATAR_SANDBOX', '', 'LIVEAVATAR_SANDBOX'),
    ('LIVEAVATAR_SANDBOX', 'typo', 'LIVEAVATAR_SANDBOX'),
    ('LESSA_AUTH_ORIGIN', 'http://fixture.test', 'canonical HTTPS'),
    ('DATABASE_URL', 'host=db.fixture.test sslmode=require', 'verify-full'),
    ('LESSA_POSTGRES_MIGRATE', 'true', 'separate migration'),
])
def test_live_configuration_fails_closed(pilot_settings, monkeypatch, key, value, message):
    enable_live(monkeypatch)
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match=message):
        configure(live=True)


@pytest.mark.parametrize('enabled', [False, True])
def test_managed_live_socket_requires_opt_in_and_ownership(isolated, monkeypatch, enabled):
    service, a, b = isolated
    enable_live(monkeypatch)
    monkeypatch.setenv('LESSA_MANAGED_LIVE', str(enabled).lower())
    enroll(service, a, 'LiveA')
    enroll(service, b, 'LiveB')
    thread = classroom(a, 'Live geometry')
    called = []

    async def gemini(ws, lock, teaching, run):
        called.append('live')
        await ws.send_json({'type': 'mock_live_ready'})

    monkeypatch.setattr(main, 'serve_gemini', gemini)
    assert a.get(f'/api/threads/{thread}').json()['demo_mode'] is not enabled
    url = f'/ws/lesson?mode=live&thread_id={thread}'
    for client, origin in ((b, LOCAL_ORIGIN), (a, 'https://other.invalid')):
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect(url, headers={'Origin': origin}, subprotocols=['lessa.v1']):
                pass
    with a.websocket_connect(url, headers=HEADERS, subprotocols=['lessa.v1']) as ws:
        assert ws.receive_json()['type'] == ('mock_live_ready' if enabled else 'error')
    assert called == (['live'] if enabled else [])


def test_managed_avatar_keeps_origin_and_ownership_checks(isolated, monkeypatch):
    service, a, b = isolated
    enable_live(monkeypatch)
    enroll(service, a, 'AvatarA')
    enroll(service, b, 'AvatarB')
    thread = classroom(a, 'Live video')
    path = f'/api/threads/{thread}/avatar'
    monkeypatch.setattr(avatar, '_leases', {})
    calls = []
    session = '8b9ff095-3587-440b-b841-cdeca064aef3'
    real_client = httpx.AsyncClient

    def vendor(request):
        action = request.url.path.rsplit('/', 1)[-1]
        calls.append(action)
        data = {'session_id': session, 'session_token': 'private-token'} if action == 'token' else {
            'session_id': session, 'livekit_url': 'wss://room.fixture.test',
            'livekit_client_token': 'viewer-token', 'ws_url': 'wss://avatar.fixture.test'}
        return httpx.Response(200, json={'code': 1000, 'data': data})

    monkeypatch.setattr(avatar.httpx, 'AsyncClient',
                        lambda **kwargs: real_client(transport=httpx.MockTransport(vendor), **kwargs))
    assert a.post(path).status_code == 403
    assert b.post(path, headers=HEADERS).status_code == 404
    assert calls == []
    assert a.get(f'/api/threads/{thread}').json()['teacher']['video_mode'] == 'sandbox'
    started = a.post(path, headers=HEADERS)
    assert started.status_code == 200, started.text
    assert 'private-token' not in started.text
    assert started.json()['duration_seconds'] == 60
    assert a.delete(f'{path}/{session}', headers=HEADERS).status_code == 204
    assert calls == ['token', 'start', 'stop']
