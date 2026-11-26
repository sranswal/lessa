import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import learner, question_generation
from app.main import app
from app.workspace import db
from test_learner import diagnostic
from test_workspace import database, headers, sign_in


def triangle(difficulty=1, **overrides):
    return {
        'concept_id':'hypotenuse','difficulty':difficulty,'vertices':'DEF',
        'right_at':1,'answer':'DF', **({'acute_angle':35} if difficulty==2 else {}), **overrides,
    }


@pytest.mark.parametrize('variant',[
    triangle(answer='DE'),
    triangle(vertices='DDF'),
    triangle(unexpected='free text'),
    triangle(right_at='1'),
    triangle(difficulty=2),
])
def test_invalid_variant_cannot_be_scored(variant):
    with pytest.raises((ValueError,ValidationError)):
        question_generation.validate_variant(variant,learner.BANK['hyp-1'],'Objective')


def test_slope_difficulty_has_a_verifiable_rubric():
    variant = {'concept_id':'slope','difficulty':3,'x1':-1,'y1':8,'x2':3,'y2':-4,'answer':-3}
    checked = question_generation.validate_variant(variant,learner.BANK['slope-2'],'Signed slope')
    assert checked['expected']==-3
    assert learner.evaluate(checked,'-3','Divide rise by run')[0]=='correct'
    with pytest.raises(ValueError):
        question_generation.validate_variant({**variant,'y2':-5},learner.BANK['slope-2'],'Signed slope')


def test_generated_weak_question_is_persisted_and_difficulty_increases(database,monkeypatch):
    monkeypatch.setenv('DEMO_MODE','false')
    monkeypatch.setenv('GEMINI_API_KEY','test-double-key')
    calls = []

    async def propose(key,model,concept,difficulty):
        calls.append((concept,difficulty))
        if len(calls)==2:
            return triangle(vertices='GHI',answer='GI')
        return triangle(difficulty)

    monkeypatch.setattr(question_generation,'request_variant',propose)
    path = '/api/learner/targeted-practice'
    with TestClient(app) as client:
        assert client.post(path).status_code==401
        auth = headers(sign_in(client))
        session,body = diagnostic(client,auth)
        client.post(f"/api/learner/assessments/{session['id']}/submit",headers=auth,json=body)
        first = client.post(path,headers=auth).json()
        assert first['target']['title']=='Identifying the hypotenuse'
        assert first['questions'][0]['difficulty']==1
        assert first['questions'][0]['source']=='gemini' and 'expected' not in first['questions'][0]
    # The snapshot, not the provider, supplies the rubric on a later process lifespan.
    with TestClient(app) as client:
        def submit(assessment, answer):
            request = {'answers':[{'id':assessment['questions'][0]['id'],'answer':answer,
                                   'reasoning':'It is opposite the right angle.'}]}
            url = f"/api/learner/assessments/{assessment['id']}/submit"
            response = client.post(url,headers=auth,json=request).json()
            assert client.post(url,headers=auth,json=request).json()==response
            return response['concepts'][0]

        assert submit(first,'DF')['attempts']==2
        second = client.post(path,headers=auth,json={'concept_id':'hypotenuse'}).json()
        assert second['questions'][0]['difficulty']==1
        assert submit(second,'GI')['attempts']==3
        challenge = client.post(path,headers=auth,json={'concept_id':'hypotenuse'}).json()
        assert challenge['questions'][0]['difficulty']==2
        assert '35°' in challenge['questions'][0]['prompt']
        assert calls==[('hypotenuse',1),('hypotenuse',1),('hypotenuse',2)]


@pytest.mark.parametrize('failure',['timeout','invalid'])
def test_provider_failure_preserves_fallback_and_never_leaks_answers(database,monkeypatch,failure):
    monkeypatch.setenv('DEMO_MODE','false')
    monkeypatch.setenv('GEMINI_API_KEY','test-double-key')

    async def unavailable(*_):
        if failure=='timeout':
            raise TimeoutError
        return triangle(answer='DE')

    monkeypatch.setattr(question_generation,'request_variant',unavailable)
    with TestClient(app) as client:
        auth=headers(sign_in(client))
        url='/api/learner/targeted-practice'
        response=client.post(url,headers=auth,json={'concept_id':'hypotenuse'})
        assert response.status_code==201
        question=response.json()['questions'][0]
        assert question['source']=='bank' and question['id']=='hyp-1' and 'expected' not in question
        with db() as conn:
            assert conn.execute('SELECT count(*) FROM learner_attempts').fetchone()[0]==0


def test_stronger_hypotenuse_fallback_requires_inference(database):
    with TestClient(app) as client:
        token = sign_in(client)
        student = client.get('/api/me',headers=headers(token)).json()['id']
        with db() as conn:
            learner.record(conn,student,'one','practice',learner.BANK['hyp-1'],'AC','Opposite the right angle')
            learner.record(conn,student,'two','practice',learner.BANK['hyp-2'],'QR','Opposite the right angle')
        result = client.post('/api/learner/targeted-practice',headers=headers(token),
                             json={'concept_id':'hypotenuse'}).json()['questions'][0]
        assert result['source']=='bank' and result['difficulty']==2 and '55°' in result['prompt']
