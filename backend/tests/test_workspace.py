import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app import main
from app.main import app
from app.teacher import teacher_prompt
from app.workspace import db


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setenv('LESSA_DB_PATH', str(tmp_path / 'lessa.sqlite3'))
    monkeypatch.setenv('LESSA_DEMO_PASSWORD', 'fixture-password-only')
    monkeypatch.setenv('LESSA_TEACHER_PASSWORD', 'fixture-teacher-only')
    monkeypatch.setenv('DEMO_MODE', 'true')
    monkeypatch.setenv('LESSA_ALLOW_LEGACY_WS', 'false')


def sign_in(client):
    response = client.post('/api/demo/sign-in', json={
        'email': 'ananya.sharma@lessa.demo', 'password': 'fixture-password-only',
    })
    assert response.status_code == 200
    return response.json()['token']


def headers(token):
    return {'Authorization': f'Bearer {token}'}


def teacher_headers(client):
    response = client.post('/api/demo/sign-in', json={
        'email': 'teacher@lessa.demo', 'password': 'fixture-teacher-only',
    })
    assert response.status_code == 200
    assert response.json()['student']['role'] == 'teacher'
    return headers(response.json()['token'])


def lesson(client, thread_id, token):
    return client.websocket_connect(
        f'/ws/lesson?mode=demo&thread_id={thread_id}',
        subprotocols=['lessa.v1', f'session.{token}'],
    )


def send_turn(ws, text):
    ws.send_json({'type': 'user_text', 'text': text})
    events = []
    while (event := ws.receive_json())['type'] != 'turn_complete':
        events.append(event)
    return events


def test_only_provisioned_accounts_are_accessible(database):
    with TestClient(app) as client:
        assert client.get('/api/threads').status_code == 401
        assert client.post('/api/demo/sign-in', json={
            'email': 'someone@else.test', 'password': 'fixture-password-only',
        }).status_code == 401
        assert client.post('/api/demo/sign-in', json={
            'email': 'ananya.sharma@lessa.demo', 'password': 'incorrect-password',
        }).status_code == 401
        invalid = client.post('/api/demo/sign-in', json={'password': 'do-not-echo'})
        assert invalid.status_code == 422 and 'do-not-echo' not in invalid.text
        token = sign_in(client)
        student = client.get('/api/me', headers=headers(token)).json()
        assert student['name'] == 'Ananya Sharma'
        assert student['initials'] == 'AS'
        assert student['academic_level'] == 'Class 10'
        assert {s['id'] for s in student['enrolled_subjects']} == {'math', 'physics', 'chemistry', 'programming'}
        assert student['checks'] == {'answered': 0, 'correct': 0}
        with db() as conn:
            assert {r[0] for r in conn.execute('SELECT handle FROM students')} == {
                'ananya.sharma@lessa.demo', 'teacher@lessa.demo',
            }
            assert conn.execute('SELECT digest FROM credentials').fetchone()[0] != token
            assert conn.execute('SELECT passcode_hash FROM students').fetchone()[0] != 'fixture-password-only'
        assert client.delete('/api/me/session', headers=headers(token)).status_code == 204
        assert client.get('/api/me', headers=headers(token)).status_code == 401


def test_open_subject_class_preserves_board_and_teacher_without_curriculum_topic(database):
    with TestClient(app) as client:
        token = sign_in(client)
        auth = headers(token)
        subjects = {subject['id']: subject for subject in client.get('/api/catalog', headers=auth).json()}
        math = client.post('/api/threads', headers=auth, json={'subject_id': 'math'}).json()
        physics = client.post('/api/threads', headers=auth, json={'subject_id': 'physics'}).json()
        for thread in (math, physics):
            assert thread['topic_id'] is None and thread['chapter_id'] is None
            with lesson(client, thread['id'], token) as ws:
                assert ws.receive_json()['type'] == 'connected'
                assert any(event['type'] == 'whiteboard' for event in send_turn(ws, 'Show me an example.'))
            saved = client.get(f"/api/threads/{thread['id']}", headers=auth).json()
            assert saved['board']['revision'] > 0
            assert saved['teacher'] == subjects[thread['subject_id']]['teacher']
        assert subjects['math']['teacher']['voice'] != subjects['physics']['teacher']['voice']
        history = client.get('/api/threads?subject=math', headers=auth).json()
        assert [thread['id'] for thread in history] == [math['id']]
        wrong_subject = client.post('/api/threads', headers=auth,
                                    json={'subject_id': 'physics', 'topic_id': 'linear'})
        assert wrong_subject.status_code == 422
        unseen = client.post('/api/threads', headers=auth, json={'subject_id': 'astronomy'})
        assert unseen.status_code == 404


def test_ownership_requires_a_session_and_matching_owner(database):
    with TestClient(app) as client:
        token = sign_in(client)
        with db() as conn:
            # Inject an existing foreign owner directly to exercise row-level authorization.
            conn.execute("INSERT INTO students(id,name,handle,salt,passcode_hash) VALUES ('other','Other','other','x','x')")
            conn.execute("""
                INSERT INTO threads(id,student_id,topic_id,last_topic)
                VALUES ('foreign','other','linear','Linear functions')
            """)
        assert client.get('/api/threads', headers=headers(token)).json() == []
        assert client.get('/api/threads/foreign', headers=headers(token)).status_code == 404
        assert client.get('/api/threads/foreign/board', headers=headers(token)).status_code == 404
        assert client.post('/api/threads/foreign/runs/unknown/complete',
                           headers=headers(token)).status_code == 404
        with pytest.raises(WebSocketDisconnect):
            with lesson(client, 'foreign', token):
                pass
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect('/ws/lesson?mode=demo'):
                pass


def test_configured_websocket_origin_requires_allowed_origin_and_session(database, monkeypatch):
    origin = 'https://learn.example.test'
    monkeypatch.setattr(main, 'allowed_origins', [origin])
    monkeypatch.setenv('LESSA_ALLOW_LEGACY_WS', 'true')
    with TestClient(app) as client:
        token = sign_in(client)
        thread = client.post('/api/threads', headers=headers(token), json={'topic_id': 'linear'}).json()
        url = f"/ws/lesson?mode=demo&thread_id={thread['id']}"
        protocols = ['lessa.v1', f'session.{token}']
        for request_headers in [{}, {'Origin': 'https://other.example.test'}]:
            with pytest.raises(WebSocketDisconnect):
                with client.websocket_connect(url, headers=request_headers, subprotocols=protocols):
                    pytest.fail('Unlisted origin was accepted')
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect('/ws/lesson?mode=demo', headers={'Origin': origin}):
                pytest.fail('Anonymous lesson was accepted')
        with client.websocket_connect(url, headers={'Origin': origin}, subprotocols=protocols) as socket:
            assert socket.accepted_subprotocol == 'lessa.v1'
            socket.receive_json()
            socket.receive_json()
            socket.send_json({'type': 'end_lesson'})
            assert socket.receive_json()['type'] == 'lesson_ended'


def test_demo_turns_and_board_survive_app_restart(database):
    with TestClient(app) as client:
        token = sign_in(client)
        auth = headers(token)
        catalog = client.get('/api/catalog', headers=auth).json()
        math = next(subject for subject in catalog if subject['id'] == 'math')
        assert [t['id'] for t in math['topics']] == ['pythagoras', 'linear']
        created = client.post('/api/threads', headers=auth, json={'topic_id': 'linear'})
        assert created.status_code == 201
        thread_id = created.json()['id']
        url = f'/api/threads/{thread_id}'
        with pytest.raises(WebSocketDisconnect):
            with lesson(client, thread_id, 'invalid'):
                pass
        with lesson(client, thread_id, token) as socket:
            opened = socket.receive_json()
            assert socket.accepted_subprotocol == 'lessa.v1'
            socket.receive_json()
            send_turn(socket, 'Teach me slope')
            correction = send_turn(socket, 'By one')
            assert any(e.get('outcome') == 'incorrect' for e in correction)
            with lesson(client, thread_id, token) as duplicate:
                assert 'already' in duplicate.receive_json()['message']
            socket.send_json({'type': 'end_lesson'})
            assert socket.receive_json()['type'] == 'lesson_ended'
        completed = client.post(f"{url}/runs/{opened['session_id']}/complete", headers=auth)
        assert completed.status_code == 200 and completed.json()['ended_at']
        before = client.get(url, headers=auth).json()
        assert before['context']['checks'][0]['response'] == 'By one'
        assert before['context']['checks'][0]['outcome'] == 'incorrect'
        assert [m['role'] for m in before['messages']] == ['student', 'tutor'] * 2
        before_board = client.get(f'{url}/board', headers=auth).json()
        assert before_board['revision'] > 0
        assert client.get('/api/me', headers=auth).json()['checks'] == {'answered': 1, 'correct': 0}

    with TestClient(app) as client:
        assert client.get('/api/me', headers=auth).status_code == 200
        assert client.get('/api/threads?subject=math', headers=auth).json()[0]['id'] == thread_id
        assert client.get(url, headers=auth).json()['messages'] == before['messages']
        prompt = teacher_prompt('Linear functions', 'beginner', before['context'])
        assert 'By one' in prompt and 'historical learner data' in prompt
        with lesson(client, thread_id, token) as socket:
            resumed = socket.receive_json()
            assert resumed['session_id'] != opened['session_id']
            assert resumed['board'] == before_board
            socket.receive_json()
            events = send_turn(socket, 'Explain simpler')
            assert any('earlier check' in event.get('text', '') for event in events)
            assert min(e['revision'] for e in events if e['type'] == 'whiteboard') > before_board['revision']
            socket.send_json({'type': 'end_lesson'})
            assert socket.receive_json()['type'] == 'lesson_ended'


def test_password_rotation_preserves_threads_and_revokes_token(database, monkeypatch):
    with TestClient(app) as client:
        token = sign_in(client)
        thread = client.post('/api/threads', headers=headers(token), json={'topic_id': 'forces'}).json()
    monkeypatch.setenv('LESSA_DEMO_PASSWORD', 'rotated-test-password')
    with TestClient(app) as client:
        assert client.get('/api/me', headers=headers(token)).status_code == 401
        response = client.post('/api/demo/sign-in', json={
            'email': 'ananya.sharma@lessa.demo', 'password': 'rotated-test-password',
        })
        assert client.get('/api/threads', headers=headers(response.json()['token'])).json()[0]['id'] == thread['id']



def test_process_restart_during_committed_whiteboard_delivery(database):
    with TestClient(app) as client:
        token = sign_in(client)
        thread = client.post('/api/threads', headers=headers(token),
                             json={'topic_id': 'pythagoras'}).json()['id']
    # The child uses this test's disposable database. Stop it after sending the
    # first board frame, before the scripted response can finish streaming.
    child = '''
import os
from fastapi.testclient import TestClient
from app import main

send = main.send_safe

async def crash_after_first_board(socket, lock, payload):
    await send(socket, lock, payload)
    if payload.get('type') == 'whiteboard':
        os._exit(73)

main.send_safe = crash_after_first_board
thread = os.environ['LESSA_CRASH_THREAD']
token = os.environ['LESSA_CRASH_TOKEN']
with TestClient(main.app) as client:
    with client.websocket_connect('/ws/lesson?mode=demo&thread_id=' + thread,
                                  subprotocols=['lessa.v1', 'session.' + token]) as socket:
        assert socket.receive_json()['type'] == 'connected'
        socket.send_json({'type': 'user_text', 'text': 'Explain the Pythagorean theorem'})
        while socket.receive_json()['type'] != 'turn_complete':
            pass
'''
    environment = dict(os.environ, LESSA_CRASH_THREAD=thread, LESSA_CRASH_TOKEN=token,
                       PYTHON_DOTENV_DISABLED='1')
    result = subprocess.run([sys.executable, '-c', child], env=environment, timeout=20,
                            cwd=Path(__file__).resolve().parents[1], capture_output=True)
    assert result.returncode == 73
    with TestClient(app) as client:
        restored = client.get(f'/api/threads/{thread}', headers=headers(token)).json()
        assert any(event['action'] == 'triangle' for event in restored['board']['events'])
        assert restored['messages'][0]['text'] == 'Explain the Pythagorean theorem'
        with lesson(client, thread, token) as socket:
            event = socket.receive_json()
            assert event['type'] == 'connected' and event['board'] == restored['board']
            socket.send_json({'type': 'end_lesson'})
            while socket.receive_json()['type'] != 'lesson_ended':
                pass
