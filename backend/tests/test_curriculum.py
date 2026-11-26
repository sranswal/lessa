from fastapi.testclient import TestClient

from app.main import app
from test_workspace import database, headers, sign_in, teacher_headers


def test_chapter_threads_chat_restoration_and_quiz(database):
    with TestClient(app) as client:
        token = sign_in(client)
        auth = headers(token)
        math = client.get('/api/catalog', headers=auth).json()[0]
        assert [c['display_order'] for c in math['chapters']] == list(range(1, 15))
        assert math['chapters'][5]['title'] == 'Triangles'
        assert all(c['assessment_available'] for ch in math['chapters'] for c in ch['concepts'])
        chapter = {'chapter_id': 'triangles'}
        first, second = [client.post('/api/threads', headers=auth, json=chapter).json() for _ in range(2)]
        assert first['id'] != second['id'] and first['concept_id'] is None
        targeted = client.post('/api/threads', headers=auth, json={**chapter, 'concept_id': 'bpt'}).json()
        assert targeted['concept_id'] == 'bpt'
        path = '/api/threads/' + first['id']
        assert client.patch(path, headers=auth, json={'title': 'Homework doubts'}).json()['title'] == 'Homework doubts'
        with client.websocket_connect(
            '/ws/lesson?mode=demo&interaction=chat&thread_id=' + first['id'],
            subprotocols=['lessa.v1', f'session.{token}'],
        ) as socket:
            assert socket.receive_json()['type'] == 'connected'
            socket.send_json({'type': 'user_text', 'text': 'Explain similar figures'})
            events = []
            while (event := socket.receive_json())['type'] != 'turn_complete':
                events.append(event)
            assert {'assistant_transcript', 'whiteboard'} <= {e['type'] for e in events}
            socket.send_json({'type': 'end_lesson'})
            assert socket.receive_json()['type'] == 'lesson_ended'
        restored = client.get(path, headers=auth).json()
        assert len(restored['messages']) == 2 and restored['board']['revision'] == 1
        assert restored['runs'][0]['ended_at']
        assert client.get('/api/learner', headers=auth).json()['evidence'] == []
        assert client.patch(path, headers=auth, json={'archived': True}).is_success
        listed = client.get('/api/threads?chapter_id=triangles', headers=auth).json()
        assert {t['id'] for t in listed} == {second['id'], targeted['id']}
        assert client.get('/api/threads?archived=true', headers=auth).json()[0]['id'] == first['id']
        assert client.patch(path, headers=auth, json={'archived': False}).is_success
        for concept, answer in [('bpt', '6'), ('hcf-lcm', '36')]:
            quiz = client.post('/api/learner/assessments', headers=auth,
                               json={'kind': 'concept_quiz', 'concept_id': concept}).json()
            submit = f"/api/learner/assessments/{quiz['id']}/submit"
            submission = {'answers': [{'id': quiz['questions'][0]['id'], 'answer': answer}]}
            for _ in range(2):
                result = client.post(submit, headers=auth, json=submission).json()
                assert result['attempts'][0]['outcome'] == 'correct'
                assert result['concepts'][0]['attempts'] == 1 and result['concepts'][0]['due_on']
        for chapter in math['chapters']:
            result = client.post('/api/learner/assessments', headers=auth,
                                 json={'kind': 'chapter_quiz', 'chapter_id': chapter['id']}).json()
            assert result['questions']
        teacher = teacher_headers(client)
        report = client.get('/api/learner/teacher-insights', headers=teacher).json()
        assert len(report['chapters']) == 14
        assert [p['synthetic'] for p in report['roster']] == [False] + [True] * 6
        assert report['roster'][0]['assessed'] == 2
        assert client.get('/api/threads', headers=teacher).status_code == 401
