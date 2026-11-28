import pytest
from fastapi.testclient import TestClient

from app import curriculum, learner
from app.main import app
from app.teacher import teacher_prompt
from app.teaching import TeachingSession
from app.workspace import db
from test_workspace import database, headers, lesson, send_turn, sign_in, teacher_headers


def diagnostic(client, auth):
    session = client.post('/api/learner/assessments', headers=auth, json={'kind':'diagnostic'}).json()
    answers = {
        'root-1': ('7','Seven times seven.'),
        'angle-1': ('90','That corner is 90 degrees.'),
        'hyp-1': ('AB','It looks the longest.'),
        'pyth-1': ('5','Add the squares and take the square root.'),
        'coord-1': ('2','It is the first coordinate.'),
        'slope-1': ('2','Divide the rise by the run.'),
    }
    assert all('expected' not in q for q in session['questions'])
    return session, {'answers': [
        {'id':q['id'], 'answer':answers[q['id']][0], 'reasoning':answers[q['id']][1]}
        for q in session['questions']
    ]}


def test_concept_graph_and_unauthenticated_access(database):
    with TestClient(app) as client:
        assert client.get('/api/learner').status_code == 401
        assert client.get('/api/learner/teacher-insights').status_code == 401
        auth = headers(sign_in(client))
        graph = client.get('/api/learner',headers=auth).json()['concepts']
        assert len(graph) == 8 + len(curriculum.CONCEPT_BY_ID)
        assert all(c['estimate'] is None and c['status']=='unassessed' for c in graph)
        by_id = {c['id']:c for c in graph}
        assert by_id['pythagoras']['prerequisites'] == ['squares','hypotenuse']
        assert by_id['linear']['prerequisites'] == ['slope']
        def walk(key, visited):
            assert key not in visited
            for parent in by_id[key]['prerequisites']:
                walk(parent, visited | {key})
        for key in by_id:
            walk(key,set())


def test_diagnostic_skip_retry_and_persisted_evidence(database):
    with TestClient(app) as client:
        auth = headers(sign_in(client))
        session, body = diagnostic(client,auth)
        path = '/api/learner/assessments/' + session['id']
        assert client.post(path+'/skip',headers=auth).json()['state']=='skipped'
        assert client.get('/api/learner',headers=auth).json()['evidence']==[]
        session, body = diagnostic(client,auth)
        assert client.post(path+'/submit',headers=auth,json={'answers':[]}).status_code==422
        first = client.post(path+'/submit',headers=auth,json=body).json()
        second = client.post(path+'/submit',headers=auth,json=body).json()
        assert first==second
        assert first['recommendation']['action']=='Revisit a misconception'
        assert first['recommendation']['activity']=='targeted'
        assert 'saved answer' in first['recommendation']['reason']
        assert first['recommendation']['concept_id']=='hypotenuse'
        assert next(c for c in first['concepts'] if c['id']=='hypotenuse')['status']=='weak'
    with TestClient(app) as client:
        saved = client.get('/api/learner',headers=auth).json()
        assert len(saved['evidence'])==6
        assert len(saved['review_history'])==6
        assert saved['diagnostic']=='completed'
        assert saved['recommendation'] == first['recommendation']
        assert saved['completed_assessments'] == [{'kind': 'diagnostic', 'count': 1}]


@pytest.mark.parametrize(('key','answer','reason','category'), [
    ('hyp-1','AB','It looks the longest','visual_length'),
    ('hyp-1','AB','It is perpendicular to BC','perpendicular_side'),
    ('pyth-1','1','I subtract the squares and then take the square root','formula_application'),
    ('pyth-1','6','I add the squares then take the square root','arithmetic'),
    ('hyp-1','AB','I guessed',None),
])
def test_reasoning_categories(key,answer,reason,category):
    assert learner.evaluate(learner.BANK[key],answer,reason)[2]==category


def test_guided_demo_closes_the_learning_loop_and_restores_context(database):
    with TestClient(app) as client:
        token = sign_in(client)
        auth = headers(token)
        assessment, body = diagnostic(client,auth)
        client.post(f"/api/learner/assessments/{assessment['id']}/submit",headers=auth,json=body)
        thread = client.post('/api/threads',headers=auth,json={'topic_id':'pythagoras'}).json()['id']
        with lesson(client,thread,token) as ws:
            before = ws.receive_json()
            ws.receive_json()
            decision = before['learner']['decision']
            assert decision['action']=='Revisit a misconception'
            guided = send_turn(ws,learner.GUIDED_REQUEST)
            assert any('highlighted diagonal' in item.get('text','') for item in guided)
            assert any(item['type']=='whiteboard' for item in guided)
            assert any('Triangle PQR' in item.get('question','') for item in guided if item.get('question'))
            feedback = send_turn(ws,'QR because it is opposite the right angle')
            after = next(item['learner']['decision'] for item in feedback if item['type']=='teaching_state')
            assert after['mastery'] > decision['mastery']
            assert after['action'] != decision['action']
            ws.send_json({'type':'end_lesson'})
            assert ws.receive_json()['type']=='lesson_ended'
        detail = client.get(f'/api/threads/{thread}',headers=auth).json()
        prior = client.get('/api/learner',headers=auth).json()
        misconception = next(a for a in prior['evidence'] if a['category']=='visual_length')
        assert misconception['resolved_by']
        assert client.get('/api/learner/teacher-insights', headers=auth).status_code == 403
        teacher = client.get('/api/learner/teacher-insights',headers=teacher_headers(client)).json()
        assert teacher['learners']==7 and teacher['misconceptions']==[]
        assert teacher['concepts'][2]['assessed']==1
    with TestClient(app) as client:
        with lesson(client,thread,token) as ws:
            restored = ws.receive_json()
            assert restored['board']==detail['board']
            assert restored['learner']['decision']==after
            prompt = teacher_prompt('Pythagorean theorem','beginner',learner_context=restored['learner'])
            assert after['action'] in prompt and 'QR' in prompt


def test_review_interval_and_duplicate_safe_update(database):
    with TestClient(app) as client:
        student = client.get('/api/me',headers=headers(sign_in(client))).json()['id']
        with db() as conn:
            question = learner.BANK['root-1']
            learner.record(conn,student,'1','practice',question,'7','7 times 7')
            learner.record(conn,student,'1','practice',question,'7')
            initial = conn.execute('SELECT attempts,estimate FROM concept_mastery').fetchone()
            assert initial['attempts']==1 and initial['estimate']<80
            assert conn.execute('SELECT interval_days FROM review_schedule').fetchone()[0]==2
            learner.record(conn,student,'2','review',learner.BANK['root-2'],'11','11 times 11')
            assert conn.execute('SELECT interval_days FROM review_schedule').fetchone()[0]==4
            learner.record(conn,student,'3','review',question,'6','I guessed')
            assert conn.execute('SELECT interval_days FROM review_schedule').fetchone()[0]==1
            assert conn.execute('SELECT count(*) FROM review_history').fetchone()[0]==3
            learner.record(conn,student,'4','practice',learner.BANK['hyp-1'],'not sure')
            assert next(c for c in learner.graph(conn,student) if c['id']=='hypotenuse')['estimate'] is None


def test_reasoning_tool_requires_verbatim_evidence():
    session = TeachingSession('Pythagorean theorem')
    session.apply({'strategy':'check_understanding','question':learner.BANK['hyp-1']['prompt']},{})
    session.observe('AB because it seems like the longest side')
    update = {'strategy':'correct_misconception','outcome':'incorrect','reasoning_category':'visual_length'}
    with pytest.raises(ValueError):
        session.apply({**update,'reasoning_evidence':'Student was distracted'},{})
    session.apply({**update,'reasoning_evidence':'seems like the longest side'},{})
    assert session.results[-1].reasoning_category=='visual_length'


def test_assessment_foreign_ownership(database):
    with TestClient(app) as client:
        auth = headers(sign_in(client))
        with db() as conn:
            conn.execute("INSERT INTO students(id,name,handle,salt,passcode_hash) VALUES ('foreign','Other','other','x','x')")
            conn.execute("""
                INSERT INTO assessment_sessions(id,student_id,kind,question_ids,created_at)
                VALUES ('foreign','foreign','practice','["root-1"]','2026-01-01')
            """)
        assert client.post('/api/learner/assessments/foreign/submit',headers=auth,json={'answers':[]}).status_code==404
        assert client.post('/api/learner/assessments/foreign/skip',headers=auth).status_code==404


def test_review_endpoint_scores_answers_and_uses_existing_schedule(database):
    with TestClient(app) as client:
        auth = headers(sign_in(client))
        path = '/api/learner/assessments'
        choice = {'kind':'review','concept_id':'squares'}
        assert client.post(path,headers=auth,json=choice).status_code==409
        session, body = diagnostic(client,auth)
        client.post(f"{path}/{session['id']}/submit",headers=auth,json=body)
        review = client.post(path,headers=auth,json=choice).json()
        question = review['questions'][0]
        assert question['id']=='root-2'
        result = client.post(f"{path}/{review['id']}/submit",headers=auth,json={'answers':[
            {'id':'root-2','answer':'11','reasoning':'11 times 11 is 121'},
        ]}).json()
        assert result['concepts'][0]['attempts']==2
        assert result['concepts'][0]['interval_days']==4


def test_existing_bank_checks_import_idempotently(database):
    with TestClient(app) as client:
        auth = headers(sign_in(client))
        thread = client.post('/api/threads',headers=auth,json={'topic_id':'linear'}).json()['id']
        with db() as conn:
            conn.execute("INSERT INTO lesson_runs(id,thread_id,mode) VALUES ('legacy',?,'demo')",(thread,))
            conn.execute('INSERT INTO check_attempts VALUES (?,?,?,?,?)',
                         ('legacy',1,learner.BANK['demo-slope']['prompt'],'By two','correct'))
            conn.execute('INSERT INTO check_attempts VALUES (?,?,?,?,?)',
                         ('legacy',2,'Unmapped check','3','correct'))
    for _ in range(2):
        with TestClient(app) as client:
            progress = client.get('/api/learner',headers=auth).json()
            assert len(progress['evidence'])==1
            assert progress['evidence'][0]['concept_id']=='slope'


def test_spoken_check_applies_scored_concept_evidence(database):
    with TestClient(app) as client:
        auth = headers(sign_in(client))
        student = client.get('/api/me', headers=auth).json()['id']
        with db() as conn:
            learner.record_check(
                conn, student, 'linear', 'spoken:coord',
                learner.BANK['coord-1']['prompt'], "It's two, because it's the first coordinate.",
                'correct',
            )
        snapshot = client.get('/api/learner', headers=auth).json()
        concept = next(row for row in snapshot['concepts'] if row['id'] == 'coordinates')
        assert concept['correct'] == 1 and concept['due_on']
