"""Opt-in acceptance against the dedicated project. Generates links without sending mail."""
import os
import secrets
from copy import copy
from urllib.parse import urlsplit

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict
from starlette.websockets import WebSocketDisconnect

from app import identity
from app.identity_provider import ProviderError, Supabase
from app.main import app
from app.workspace import db, digest
from test_identity import HEADERS, assess, classroom, connect, save_board

pytestmark = pytest.mark.skipif(os.getenv('LESSA_RUN_SUPABASE_ACCEPTANCE') != 'true',
                               reason='Requires explicit approval for a dedicated Supabase project.')


def verify_link(client, service, body, purpose):
    link = service.call('POST', '/admin/generate_link', body, admin=True)
    response = client.post('/api/auth/verify', headers=HEADERS,
                           json={'token_hash': link['hashed_token'], 'purpose': purpose})
    assert response.status_code == 200, f'{purpose} callback returned HTTP {response.status_code}'
    if purpose == 'email':
        assert client.post('/api/auth/verify', headers=HEADERS,
                           json={'token_hash': link['hashed_token'], 'purpose': purpose}).status_code == 401
    return link['user']['id'] if 'user' in link else link['id']


def complete(client, name):
    body = {'name': name, 'academic_level': 'Class 10', 'subjects': ['math'], 'language': 'hi',
            'curriculum': 'class10-math', 'mode': 'chat', 'adult': True, 'complete': True, 'step': 5}
    response = client.put('/api/auth/profile', json=body, headers=HEADERS)
    assert response.status_code == 200
    profile = response.json()
    assert profile['activity']['saved_lessons'] == 0
    return profile['id']


def test_dedicated_supabase_auth_postgres_and_isolation(monkeypatch):
    prefix = os.environ['LESSA_SUPABASE_TEST_EMAIL_PREFIX']
    assert prefix == 'test', 'Approval must match the dedicated alias prefix.'
    project = urlsplit(os.environ['SUPABASE_URL']).hostname
    info = conninfo_to_dict(os.environ['DATABASE_URL'])
    host = info['host']
    port = int(info.get('port', 5432))
    if host.endswith('.pooler.supabase.com'):
        assert port == 5432 and info['user'].split('.')[-1] == project.split('.')[0]
    else:
        assert host == 'db.' + project and port == 5432
    monkeypatch.delenv('NEON_CONNECTION_STRING', raising=False)
    monkeypatch.delenv('LESSA_DB_PATH', raising=False)
    for name, value in {
        'LESSA_POSTGRES_SCHEMA': 'lessa', 'LESSA_POSTGRES_MIGRATE': 'false',
        'LESSA_MANAGED_AUTH': 'true', 'DEMO_MODE': 'true',
        'LESSA_AUTH_ORIGIN': HEADERS['Origin'], 'LESSA_GOOGLE_AUTH': 'false',
        'GEMINI_API_KEY': '', 'LIVEAVATAR_API_KEY': '',
    }.items():
        monkeypatch.setenv(name, value)
    service = Supabase()
    project_api = os.environ['SUPABASE_URL'].rstrip('/')
    nonce = secrets.token_hex(6)
    bodies = [{'email': f'{prefix}+{nonce}-{letter}@lessa.app', 'password': secrets.token_urlsafe(26)}
              for letter in ('a', 'b')]
    external = []
    internal = []
    # No incidental pytest assert or log should contain provider response data.
    try:
        with TestClient(app) as a, TestClient(app) as b:
            assert a.get('/health').json()['storage'] == 'postgresql'
            for client, credentials, name in zip((a, b), bodies, ('Acceptance Learner A', 'Acceptance Learner B')):
                link = service.call('POST', '/admin/generate_link', {'type': 'signup', **credentials}, admin=True)
                subject = link['user']['id'] if 'user' in link else link['id']
                external.append(subject)
                assert client.post('/api/auth/login', headers=HEADERS, json=credentials).status_code == 401
                confirmation = {'token_hash': link['hashed_token'], 'purpose': 'email'}
                status = client.post('/api/auth/verify', headers=HEADERS, json=confirmation).status_code
                assert status == 200, f'Confirmation callback returned HTTP {status}'
                assert client.post('/api/auth/verify', headers=HEADERS, json=confirmation).status_code == 401
                assert client.get('/api/threads').status_code == 403
                internal.append(complete(client, name))
            assert internal[0] != internal[1]
            print('Supabase confirmation and JWKS validation passed for two aliases.')
            assert a.get('/api/me').json()['id'] == internal[0]
            assert b.get('/api/me').json()['id'] == internal[1]
            assert a.put('/api/auth/profile', json={'role': 'teacher'}, headers=HEADERS).status_code == 422
            first, second = classroom(a, 'Synthetic first class'), classroom(b, 'Synthetic second class')
            assert save_board(a, first)['revision'] > 0 and save_board(b, second)['revision'] > 0
            updated_profile = a.put('/api/auth/profile', headers=HEADERS, json={
                'name': 'Acceptance Learner A', 'academic_level': 'Class 10',
                'subjects': ['math'], 'curriculum': 'class10-math',
                'language': 'hinglish', 'mode': 'chat', 'goal': 'Review factorization',
                'complete': True, 'step': 5,
            })
            assert updated_profile.status_code == 200
            quiz = a.post('/api/learner/assessments', headers=HEADERS,
                          json={'kind': 'concept_quiz', 'concept_id': 'prime-factorization'}).json()
            missed = a.post(f"/api/learner/assessments/{quiz['id']}/submit", headers=HEADERS, json={
                'answers': [{'id': quiz['questions'][0]['id'], 'answer': '2'}],
            }).json()
            assert missed['recommendation']['activity'] == 'targeted'
            assert missed['recommendation']['concept_id'] == 'prime-factorization'
            practice = a.post('/api/learner/targeted-practice', headers=HEADERS,
                              json={'concept_id': 'prime-factorization'}).json()
            question = practice['questions'][0]
            expected = {'class10-prime-factorization': '7', 'class10-variant-prime-factorization': '5'}
            revised = a.post(f"/api/learner/assessments/{practice['id']}/submit", headers=HEADERS, json={
                'answers': [{'id': question['id'], 'answer': expected[question['id']]}],
            }).json()
            assert revised['attempts'][0]['outcome'] == 'correct'
            assert revised['recommendation'] != missed['recommendation']
            assess(a, True)
            other_assessment = assess(b, False)
            assert a.post(f'/api/learner/assessments/{other_assessment}/skip', headers=HEADERS).status_code == 404
            assert a.get('/api/learner').json()['evidence'] != b.get('/api/learner').json()['evidence']
            assert [row['id'] for row in a.get('/api/threads').json()] == [first]
            assert a.get(f'/api/threads/{second}').status_code == 404
            assert a.get(f'/api/threads/{second}/board').status_code == 404
            assert a.patch(f'/api/threads/{second}', headers=HEADERS, json={'archived': True}).status_code == 404
            assert a.get('/api/auth/profile/' + internal[1]).status_code == 404
            with pytest.raises(WebSocketDisconnect):
                with connect(a, second):
                    pass
            assert a.post('/api/auth/logout', headers=HEADERS).status_code == 204
            assert a.get('/api/me').status_code == 401
            assert a.post('/api/auth/login', headers=HEADERS, json=bodies[0]).status_code == 200
            learning_before_restart = a.get('/api/learner').json()
            cookie_a = a.cookies.get(identity.COOKIE)
            cookie_b = b.cookies.get(identity.COOKIE)
            jar_a = [copy(item) for item in a.cookies.jar]
            jar_b = [copy(item) for item in b.cookies.jar]
            private = identity.session(cookie_a, private=True)
            for key in (service.key, private['access_token']):
                headers = {'apikey': service.key, 'Accept-Profile': 'lessa'}
                if key != service.key:
                    headers['Authorization'] = 'Bearer ' + key
                response = httpx.get(project_api + '/rest/v1/students?select=id&limit=1', headers=headers, timeout=8)
                assert response.status_code in (401, 403, 404, 406), f'Data API returned HTTP {response.status_code}'
            tokens = service.password(bodies[0]['email'], bodies[0]['password'])
            h, p, s = tokens['access_token'].split('.')
            signed = ('A' if s[0] != 'A' else 'B') + s[1:]
            with pytest.raises(ProviderError):
                service.identity({**tokens, 'access_token': '.'.join((h, p, signed))})
            # Provider refresh is triggered without waiting for the real JWT to expire.
            with db() as connection:
                connection.execute('UPDATE identity_sessions SET provider_expires=? WHERE digest=?',
                                   (identity.now() - 1, digest(cookie_a)))
            assert a.get('/api/me').status_code == 200
            assert identity.session(cookie_a, private=True)['refresh_token'] != private['refresh_token']
            print('Two-user PostgreSQL isolation, REST denial, and real provider refresh passed.')
        # Lifespan ended and the shared PostgreSQL connection pool was closed.
        with TestClient(app) as a, TestClient(app) as b:
            for client, jar in ((a, jar_a), (b, jar_b)):
                for item in jar:
                    client.cookies.jar.set_cookie(item)
            assert a.get('/api/me').json()['id'] == internal[0]
            assert a.get(f'/api/threads/{first}/board').json()['revision'] > 0
            assert b.get('/api/me').json()['id'] == internal[1]
            restored_profile = a.get('/api/me').json()
            assert restored_profile['preferences']['language'] == 'hinglish'
            assert restored_profile['goal'] == 'Review factorization'
            restored_learning = a.get('/api/learner').json()
            assert restored_learning['recommendation'] == learning_before_restart['recommendation']
            assert restored_learning['evidence'] == learning_before_restart['evidence']
            print('PostgreSQL board and browser sessions restored after application restart.')
            with connect(a, first) as socket:
                assert socket.receive_json()['type'] == 'connected'
                assert a.post('/api/auth/logout', headers=HEADERS).status_code == 204
                for _ in range(12):
                    item = socket.receive()
                    if item['type'] == 'websocket.close':
                        assert item['code'] == 1008
                        break
                else:
                    pytest.fail('Revoked hosted learner socket remained open.')
            assert a.post('/api/auth/login', headers=HEADERS, json=bodies[0]).status_code == 200
            with db() as connection:
                connection.execute('UPDATE identity_sessions SET expires_at=? WHERE digest=?',
                                   (identity.now() - 1, digest(a.cookies.get(identity.COOKIE))))
            assert a.get('/api/me').status_code == 401
            verify_link(a, service, {'type': 'recovery', 'email': bodies[0]['email']}, 'recovery')
            assert a.get('/api/me').status_code == 401
            replacement = secrets.token_urlsafe(26)
            assert a.post('/api/auth/reset', headers=HEADERS, json={'password': replacement}).status_code == 200
            assert a.post('/api/auth/login', headers=HEADERS, json=bodies[0]).status_code == 401
            bodies[0]['password'] = replacement
            assert a.post('/api/auth/login', headers=HEADERS, json=bodies[0]).status_code == 200
            assert a.post('/api/auth/delete', headers=HEADERS,
                          json={**bodies[0], 'confirmation': 'DELETE'}).status_code == 202
            assert a.get('/api/me').status_code == 401
            with pytest.raises(ProviderError) as missing:
                service.call('GET', '/admin/users/' + external[0], admin=True)
            assert missing.value.status == 404
            with db() as connection:
                assert connection.execute('SELECT id FROM students WHERE id=?', (internal[0],)).fetchone() is None
            assert b.get('/api/me').status_code == 200
            identity.revoke_account(internal[1], 'disabled')
            assert b.get('/api/me').status_code == 401
            assert b.post('/api/auth/login', headers=HEADERS, json=bodies[1]).status_code == 401
            print('Recovery, reset, expiration, socket logout, deletion, and disabling passed.')
        with psycopg.connect(os.environ['DATABASE_URL'], sslmode=info.get('sslmode', 'require'), connect_timeout=6) as connection:
            assert connection.execute('SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone()[0]
            for role in ('anon', 'authenticated'):
                assert not connection.execute("SELECT has_schema_privilege(%s,'lessa','USAGE')", (role,)).fetchone()[0]
            assert connection.execute("SELECT bool_and(rowsecurity) FROM pg_tables WHERE schemaname='lessa'").fetchone()[0]
    finally:
        # Cleanup only identities created by this acceptance run, even on failure.
        for subject in external:
            with db() as connection:
                row = identity.locate(connection, service.issuer, subject)
                if row and row['student_id']:
                    connection.execute("UPDATE external_identities SET status='deleting' WHERE issuer=? AND subject=?",
                                       (service.issuer, subject))
            if row and row['student_id']:
                identity.purge_account(row['student_id'], service)
            else:
                service.delete(subject)
