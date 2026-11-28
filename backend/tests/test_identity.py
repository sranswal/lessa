import time
from urllib.parse import parse_qs, urlsplit

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app import identity
from app.identity_provider import ProviderError
from app.main import app
from app.workspace import db
from identity_fixture import FixtureProvider

LOCAL_ORIGIN = 'http://127.0.0.1:18765'
PASS = 'synthetic-test-password'
HEADERS = {'Origin': LOCAL_ORIGIN}


@pytest.fixture()
def isolated(tmp_path, monkeypatch):
    service = FixtureProvider()
    monkeypatch.setenv('LESSA_DB_PATH', str(tmp_path / 'identity.sqlite3'))
    monkeypatch.setenv('LESSA_MANAGED_AUTH', 'true')
    monkeypatch.setenv('LESSA_AUTH_ORIGIN', LOCAL_ORIGIN)
    monkeypatch.setenv('LESSA_SESSION_ENCRYPTION_KEY', Fernet.generate_key().decode())
    monkeypatch.setenv('SUPABASE_URL', 'http://127.0.0.1:54321')
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'local-fixture')
    monkeypatch.delenv('SUPABASE_JWKS_URL', raising=False)
    monkeypatch.setenv('DEMO_MODE', 'true')
    monkeypatch.setattr(identity, 'provider', lambda: service)
    identity._limiter.clear()
    with TestClient(app) as a, TestClient(app) as b:
        yield service, a, b


def enroll(service, client, prefix):
    email = prefix.lower() + '@fixture.test'
    credentials = {'email': email, 'password': PASS}
    assert client.post('/api/auth/signup', json={**credentials, 'adult': True}, headers=HEADERS).status_code == 202
    assert client.post('/api/auth/login', json=credentials, headers=HEADERS).status_code == 401
    token, purpose = service.mail[email]
    verification = client.post('/api/auth/verify', json={'token_hash': token, 'purpose': purpose}, headers=HEADERS)
    assert verification.status_code == 200, verification.text
    assert 'HttpOnly' in verification.headers['set-cookie']
    assert client.get('/api/threads').status_code == 403
    assert client.post('/api/auth/verify', json={'token_hash': token, 'purpose': purpose}, headers=HEADERS).status_code == 401
    data = {'name': prefix, 'academic_level': 'Class 10', 'curriculum': 'class10-math',
            'subjects': ['math'], 'language': 'hi', 'mode': 'chat', 'goal': 'Learn fractions',
            'adult': True, 'complete': True, 'step': 5}
    completed = client.put('/api/auth/profile', json=data, headers=HEADERS)
    assert completed.status_code == 200, completed.text
    return completed.json(), credentials, data


def classroom(client, title):
    response = client.post('/api/threads', headers=HEADERS, json={'topic_id': 'pythagoras', 'title': title})
    assert response.status_code == 201, response.text
    return response.json()['id']


def connect(client, thread, *, origin=LOCAL_ORIGIN):
    return client.websocket_connect('/ws/lesson?mode=demo&thread_id=' + thread,
                                    headers={'Origin': origin}, subprotocols=['lessa.v1'])


def save_board(client, thread):
    with connect(client, thread) as socket:
        assert socket.receive_json()['type'] == 'connected'
        socket.send_json({'type': 'user_text', 'text': 'Teach the Pythagorean theorem'})
        events = []
        while 'turn_complete' not in events:
            events.append(socket.receive_json()['type'])
        assert 'whiteboard' in events
        socket.send_json({'type': 'end_lesson'})
        while socket.receive_json()['type'] != 'lesson_ended':
            pass
    board = client.get(f'/api/threads/{thread}/board')
    assert board.status_code == 200 and board.json()['revision'] > 0
    return board.json()


def assess(client, correct):
    result = client.post('/api/learner/assessments', headers=HEADERS, json={'kind': 'diagnostic'})
    assert result.status_code == 200, result.text
    data = result.json()
    values = ['7', '90', 'AC', '5', '2', '2'] if correct else ['0'] * 6
    answers = [{'id': question['id'], 'answer': answer, 'reasoning': 'I checked each step'}
               for question, answer in zip(data['questions'], values)]
    result = client.post(f"/api/learner/assessments/{data['id']}/submit",
                         headers=HEADERS, json={'answers': answers})
    assert result.status_code == 200, result.text
    return data['id']


def test_two_learners_own_profiles_boards_assessments_and_sockets(isolated):
    service, a, b = isolated
    one, a_credentials, draft = enroll(service, a, 'LearnerA')
    two, _, _ = enroll(service, b, 'LearnerB')
    assert one['id'] != two['id']
    assert one['activity']['saved_lessons'] == two['activity']['saved_lessons'] == 0
    assert a.get('/api/me').json()['id'] == one['id']
    assert b.get('/api/me').json()['id'] == two['id']
    assert a.put('/api/auth/profile', json={**draft, 'id': two['id']}, headers=HEADERS).status_code == 422
    assert a.put('/api/auth/profile', json={**draft, 'role': 'teacher'}, headers=HEADERS).status_code == 422
    assert a.put('/api/auth/profile', json=draft, headers={'Origin': 'https://other.invalid'}).status_code == 403
    assert a.get('/api/learner/teacher-insights').status_code == 403
    assert a.get('/api/auth/profile/' + two['id']).status_code == 404
    first, second = classroom(a, 'A geometry'), classroom(b, 'B geometry')
    assert save_board(a, first) == a.get(f'/api/threads/{first}/board').json()
    assert save_board(b, second) == b.get(f'/api/threads/{second}/board').json()
    assert [item['id'] for item in a.get('/api/threads').json()] == [first]
    for path in (f'/api/threads/{second}', f'/api/threads/{second}/board'):
        assert a.get(path).status_code == 404
    assert a.patch(f'/api/threads/{second}', headers=HEADERS, json={'archived': True}).status_code == 404
    assert a.delete(f'/api/threads/{second}', headers=HEADERS).status_code == 405
    with pytest.raises(WebSocketDisconnect):
        with connect(a, second):
            pass
    with pytest.raises(WebSocketDisconnect):
        with connect(a, first, origin='https://other.invalid'):
            pass
    assess(a, True)
    second_assessment = assess(b, False)
    assert a.post(f'/api/learner/assessments/{second_assessment}/skip', headers=HEADERS).status_code == 404
    assert a.post(f'/api/learner/assessments/{second_assessment}/submit', headers=HEADERS,
                  json={'answers': []}).status_code == 404
    assert a.get('/api/learner').json() != b.get('/api/learner').json()
    assert a.post('/api/auth/logout', headers=HEADERS).status_code == 204
    assert a.get('/api/me').status_code == 401
    assert a.post('/api/auth/login', json=a_credentials, headers=HEADERS).status_code == 200
    assert a.get('/api/me').json()['id'] == one['id']
    assert a.get(f'/api/threads/{first}/board').json()['revision'] > 0


def test_lifecycle_refresh_expiration_recovery_disable_and_deletion(isolated):
    service, a, b = isolated
    one, credentials, _ = enroll(service, a, 'LearnerA')
    two, other_credentials, _ = enroll(service, b, 'LearnerB')
    thread = classroom(a, 'Persisted for deletion')
    save_board(a, thread)
    assess(a, True)
    with db() as connection:
        connection.execute('UPDATE identity_sessions SET provider_expires=? WHERE student_id=?',
                           (identity.now() - 1, one['id']))
        encrypted = connection.execute('SELECT credentials FROM identity_sessions WHERE student_id=?', (one['id'],)).fetchone()[0]
    assert credentials['email'] not in encrypted
    assert a.get('/api/me').status_code == 200 and service.refreshes == 1
    with connect(a, thread) as socket:
        assert socket.receive_json()['type'] == 'connected'
        assert a.post('/api/auth/logout', headers=HEADERS).status_code == 204
        for _ in range(12):
            event = socket.receive()
            if event['type'] == 'websocket.close':
                assert event['code'] == 1008
                break
        else:
            pytest.fail('Revoked lesson socket did not close.')
    assert a.post('/api/auth/login', json=credentials, headers=HEADERS).status_code == 200
    with connect(a, thread) as socket:
        assert socket.receive_json()['type'] == 'connected'
        with db() as connection:
            connection.execute('UPDATE identity_sessions SET expires_at=? WHERE student_id=?',
                               (identity.now() - 1, one['id']))
        while True:
            event = socket.receive()
            if event['type'] == 'websocket.close':
                assert event['code'] == 1008
                break
    assert a.get('/api/me').status_code == 401
    assert a.post('/api/auth/recover', headers=HEADERS, json={'email': credentials['email']}).status_code == 202
    token, purpose = service.mail[credentials['email']]
    assert a.post('/api/auth/verify', headers=HEADERS, json={'token_hash': token, 'purpose': purpose}).status_code == 200
    assert a.get('/api/me').status_code == 401
    new_password = 'synthetic-new-password'
    assert a.post('/api/auth/reset', headers=HEADERS, json={'password': new_password}).status_code == 200
    assert a.post('/api/auth/login', headers=HEADERS, json=credentials).status_code == 401
    credentials['password'] = new_password
    assert a.post('/api/auth/login', headers=HEADERS, json=credentials).status_code == 200
    assert a.post('/api/auth/delete', headers=HEADERS, json={**other_credentials, 'confirmation': 'DELETE'}).status_code == 401
    old = a.cookies.get(identity.COOKIE)
    service.fail_delete = True
    assert a.post('/api/auth/delete', headers=HEADERS, json={**credentials, 'confirmation': 'DELETE'}).status_code == 202
    assert identity.session(old) is None
    assert a.post('/api/auth/login', headers=HEADERS, json=credentials).status_code == 401
    service.fail_delete = False
    identity.purge_account(one['id'], service)
    with db() as connection:
        assert connection.execute('SELECT 1 FROM students WHERE id=?', (one['id'],)).fetchone() is None
        assert connection.execute('SELECT 1 FROM board_events WHERE thread_id=?', (thread,)).fetchone() is None
    assert b.get('/api/me').json()['id'] == two['id']
    identity.revoke_account(two['id'], 'disabled')
    assert b.get('/api/me').status_code == 401
    assert b.post('/api/auth/login', headers=HEADERS, json=other_credentials).status_code == 401


def test_token_claims_signature_and_demo_isolation(isolated):
    service, a, _ = isolated
    profile, credentials, _ = enroll(service, a, 'LearnerA')
    user = service.users[credentials['email']]
    for claim in ({'iss': 'https://wrong.invalid'}, {'aud': 'anon'}, {'exp': int(time.time()) - 1}, {'sub': 'unknown'}):
        with pytest.raises(ProviderError):
            service.identity(service.issue(user, **claim))
    tokens = service.issue(user)
    header, claims, signature = tokens['access_token'].split('.')
    tokens['access_token'] = '.'.join((header, claims, ('A' if signature[0] != 'A' else 'B') + signature[1:]))
    with pytest.raises(ProviderError):
        service.identity(tokens)
    assert a.post('/api/demo/sign-in', json=credentials).status_code == 404
    assert a.get('/api/me', headers={'Authorization': 'Bearer ' + service.issue(user)['access_token']}).json()['id'] == profile['id']
    a.cookies.clear()
    assert a.get('/api/me', headers={'Authorization': 'Bearer ' + service.issue(user)['access_token']}).status_code == 401
    assert a.post('/api/auth/google', headers=HEADERS).status_code == 404


def test_google_pkce_step_up_is_bound_to_current_account(isolated, monkeypatch):
    service, a, b = isolated
    one, credentials, _ = enroll(service, a, 'LearnerA')
    _, other_credentials, _ = enroll(service, b, 'LearnerB')
    monkeypatch.setenv('LESSA_GOOGLE_AUTH', 'true')
    issued = {}

    def exchange(code, verifier):
        assert len(verifier) == 64
        return service.issue(service.users[issued.pop(code)])

    monkeypatch.setattr(service, 'exchange', exchange, raising=False)
    confirmation = {'email': credentials['email'], 'confirmation': 'DELETE'}
    assert a.post('/api/auth/delete', headers=HEADERS, json=confirmation).status_code == 401
    kickoff = a.post('/api/auth/google?purpose=delete', headers=HEADERS)
    assert kickoff.status_code == 200 and 'code_challenge=' in kickoff.json()['next']
    assert 'code_verifier' not in kickoff.json()['next']
    issued['wrong-account'] = other_credentials['email']
    target = google_target(kickoff)
    failed = a.get(target + '?code=wrong-account', follow_redirects=False)
    assert failed.headers['location'] == '/login/?status=callback-failed'
    assert a.get('/api/me').json()['id'] == one['id']
    kickoff = a.post('/api/auth/google?purpose=delete', headers=HEADERS)
    issued['right-account'] = credentials['email']
    passed = a.get(google_target(kickoff) + '?code=right-account', follow_redirects=False)
    assert passed.headers['location'] == '/settings/'
    assert a.post('/api/auth/delete', headers=HEADERS, json=confirmation).status_code == 202
    assert b.get('/api/me').status_code == 200


def google_target(kickoff):
    redirect = parse_qs(urlsplit(kickoff.json()['next']).query)['redirect_to'][0]
    return urlsplit(redirect).path


def test_google_state_replay_role_and_subject_mapping(isolated, monkeypatch):
    service, a, b = isolated
    existing, _, _ = enroll(service, a, 'Existing')
    service.signup('new@fixture.test', PASS)
    external = service.users['new@fixture.test']
    external.update(confirmed=True, email=service.users['existing@fixture.test']['email'])
    monkeypatch.setenv('LESSA_GOOGLE_AUTH', 'true')
    calls = []

    def exchange(code, verifier):
        calls.append((code, len(verifier)))
        return service.issue(external, role='admin')

    monkeypatch.setattr(service, 'exchange', exchange, raising=False)
    target = google_target(b.post('/api/auth/google', headers=HEADERS))
    fake = '/api/auth/callback/' + 'a' * 32
    assert b.get(fake + '?code=wrong', follow_redirects=False).headers['location'].endswith('callback-failed')
    assert b.get(target + '?code=correct', follow_redirects=False).headers['location'] == '/app/'
    assert b.get(target + '?code=replay', follow_redirects=False).headers['location'].endswith('callback-failed')
    profile = b.get('/api/me').json()
    assert profile['role'] == 'student' and profile['id'] != existing['id']
    again = google_target(b.post('/api/auth/google', headers=HEADERS))
    assert b.get(again + '?code=again', follow_redirects=False).headers['location'] == '/app/'
    assert b.get('/api/me').json()['id'] == profile['id']
    assert calls == [('correct', 64), ('again', 64)]


def test_resend_expiration_enumeration_and_mail_budget(isolated, monkeypatch):
    service, a, _ = isolated
    email = 'resend@fixture.test'
    request = {'email': email}
    assert a.post('/api/auth/signup', json={**request, 'password': PASS, 'adult': True}, headers=HEADERS).status_code == 202
    old, _ = service.mail[email]
    service.expired_mail.add(old)
    expired = a.post('/api/auth/verify', json={'token_hash': old, 'purpose': 'email'}, headers=HEADERS)
    invalid = a.post('/api/auth/verify', json={'token_hash': 'invalid-opaque-token', 'purpose': 'email'}, headers=HEADERS)
    assert expired.status_code == invalid.status_code == 401
    assert expired.json() == invalid.json()
    sent = a.post('/api/auth/resend', json=request, headers=HEADERS)
    unknown = a.post('/api/auth/resend', json={'email': 'missing@fixture.test'}, headers=HEADERS)
    assert sent.status_code == unknown.status_code == 202 and sent.json() == unknown.json()
    new, _ = service.mail[email]
    assert new != old
    assert a.post('/api/auth/verify', json={'token_hash': new, 'purpose': 'email'}, headers=HEADERS).status_code == 200
    monkeypatch.setenv('LESSA_AUTH_MAIL_ACCOUNT_PER_MINUTE', '2')
    a_limited = a.post('/api/auth/recover', json=request, headers=HEADERS)
    assert a_limited.status_code == 429 and a_limited.headers['retry-after'] == '60'


def test_configurable_login_refresh_and_socket_budgets(isolated, monkeypatch):
    service, a, _ = isolated
    actor, password, _ = enroll(service, a, 'LearnerA')
    monkeypatch.setenv('LESSA_AUTH_LOGIN_ACCOUNT_PER_MINUTE', '1')
    assert a.post('/api/auth/login', json=password, headers=HEADERS).status_code == 429
    monkeypatch.setenv('LESSA_AUTH_LESSON_SOCKET_PER_MINUTE', '1')
    thread = classroom(a, 'Socket budget')
    with connect(a, thread) as socket:
        assert socket.receive_json()['type'] == 'connected'
        socket.send_json({'type': 'end_lesson'})
        while socket.receive_json()['type'] != 'lesson_ended':
            pass
    with pytest.raises(WebSocketDisconnect):
        with connect(a, thread):
            pass
    monkeypatch.setenv('LESSA_AUTH_REFRESH_PER_MINUTE', '1')
    for expected in (200, 429):
        with db() as connection:
            connection.execute('UPDATE identity_sessions SET provider_expires=? WHERE student_id=?',
                               (identity.now() - 1, actor['id']))
        assert a.get('/api/me').status_code == expected



def test_https_cookies_and_origin_are_required(isolated, monkeypatch):
    service, _, _ = isolated
    origin = 'https://127.0.0.1:18765'
    monkeypatch.setenv('LESSA_AUTH_ORIGIN', origin)
    with TestClient(app, base_url=origin) as client:
        email = 'secure-cookie@fixture.test'
        credentials = {'email': email, 'password': PASS}
        signup = client.post('/api/auth/signup', json={**credentials, 'adult': True},
                             headers={'Origin': origin})
        assert signup.status_code == 202
        token, purpose = service.mail[email]
        verification = client.post('/api/auth/verify', headers={'Origin': origin},
                                   json={'token_hash': token, 'purpose': purpose})
        assert verification.status_code == 200
        cookie = verification.headers['set-cookie'].lower()
        assert all(flag in cookie for flag in ('secure', 'httponly', 'samesite=lax', 'path=/'))
        assert client.post('/api/auth/logout', headers={'Origin': 'https://other.fixture.test'}).status_code == 403
        assert client.get('/api/me').status_code == 200
        assert client.post('/api/auth/logout', headers={'Origin': origin}).status_code == 204
        assert client.get('/api/me').status_code == 401
