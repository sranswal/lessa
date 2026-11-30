from fastapi.testclient import TestClient

from app.main import app
from app.workspace import db
from app import learner
from test_workspace import database, sign_in, headers, lesson, send_turn
from test_learner import diagnostic


def test_saved_recap_is_read_only_scoped_and_provider_free(database, monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY', '')
    with TestClient(app) as client:
        token = sign_in(client)
        auth = headers(token)
        thread = client.post('/api/threads', headers=auth,
                             json={'topic_id': 'pythagoras'}).json()['id']
        url = f'/api/threads/{thread}'
        assert client.get(url, headers=auth).json()['recap'] is None
        assessment, body = diagnostic(client, auth)
        client.post(f"/api/learner/assessments/{assessment['id']}/submit", headers=auth, json=body)
        with lesson(client, thread, token) as ws:
            ws.receive_json()
            ws.receive_json()
            send_turn(ws, learner.GUIDED_REQUEST)
            send_turn(ws, 'PQ because it looks longest')
        saved = client.get(url, headers=auth).json()
        recap = saved['recap']
        assert recap['version'] == 1
        assert recap['checks'][0]['outcome'] == 'incorrect'
        assert recap['practice_concept_id']
        assert recap['recommendation'] == saved['learner']['decision']
        assert recap['assessment'] == saved['learner']['evidence'][0]
        for excerpt in recap['excerpts']:
            source = next(m for m in saved['messages'] if m['id'] == excerpt['message_id'])
            assert source['text'].startswith(excerpt['text'].removesuffix('…'))
        for _ in range(2):
            current = client.get(url, headers=auth).json()
            assert current == saved
        other = client.post('/api/threads', headers=auth,
                            json={'topic_id': 'linear'}).json()['id']
        assert client.get(f'/api/threads/{other}', headers=auth).json()['recap'] is None
        with db() as conn:
            conn.execute("UPDATE threads SET student_id='lessa-demo-teacher' WHERE id=?", (thread,))
        assert client.get(url, headers=auth).status_code == 404


def test_interrupted_recap_does_not_invent_a_reply(database):
    with TestClient(app) as client:
        token = sign_in(client)
        auth = headers(token)
        thread = client.post('/api/threads', headers=auth,
                             json={'topic_id': 'pythagoras'}).json()['id']
        with lesson(client, thread, token) as ws:
            ws.receive_json()
            send_turn(ws, 'Explain Pythagoras')
        with db() as conn:
            run = conn.execute('SELECT id FROM lesson_runs WHERE thread_id=?', (thread,)).fetchone()[0]
            conn.execute('DELETE FROM messages WHERE thread_id=?', (thread,))
            conn.execute('INSERT INTO messages(run_id,thread_id,role,text) VALUES (?,?,?,?)',
                         (run, thread, 'student', 'Why? ' * 100))
        recap = client.get(f'/api/threads/{thread}', headers=auth).json()['recap']
        assert recap['pending_reply'] is True
        assert len(recap['excerpts']) == 1
        assert len(recap['excerpts'][0]['text']) == 241
        assert recap['checks'] == []
        assert recap['assessment'] is None
