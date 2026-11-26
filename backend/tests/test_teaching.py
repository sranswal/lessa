import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from google.genai import types

from app.main import LiveBoard, app, handle_response
from app.teacher import teacher_prompt
from app.teaching import TeachingSession


def turn(ws, text):
    ws.send_json({'type': 'user_text', 'text': text})
    received = []
    while (event := ws.receive_json())['type'] != 'turn_complete':
        received.append(event)
    return received


def snapshot(events):
    return next(event for event in events if event['type'] == 'teaching_state')


def test_preferences_and_session_isolation_are_enforced():
    assert 'everyday language' in teacher_prompt('Slope', 'beginner')
    assert 'guided practice' in teacher_prompt('Slope', 'intermediate')
    assert 'deeper derivations' in teacher_prompt('Slope', 'advanced')
    client = TestClient(app)
    with client.websocket_connect('/ws/lesson?mode=demo&level=advanced') as first:
        first_id = first.receive_json()['session_id']
        assert first.receive_json()['level'] == 'advanced'
        intro = turn(first, 'Explain the Pythagorean theorem')
        assert snapshot(intro)['objective']
        assert any('squaring is increasing' in e.get('text', '') for e in intro)
        with client.websocket_connect('/ws/lesson?mode=demo&level=beginner') as second:
            assert first_id != second.receive_json()['session_id']
            fresh = second.receive_json()
            assert fresh['level'] == 'beginner' and fresh['objective'] is None
        simpler = turn(first, "I don't understand")
        assert snapshot(simpler)['strategy'] == 'simplify'
        assert snapshot(simpler)['level'] == 'advanced'
        assert any(e.get('action') == 'highlight' for e in simpler)
    with client.websocket_connect('/ws/lesson?mode=demo&level=expert') as invalid:
        assert invalid.receive_json()['type'] == 'error'


def test_algebra_misconception_correction_and_followup():
    with TestClient(app).websocket_connect('/ws/lesson?mode=demo&topic=Linear+functions&level=beginner') as ws:
        ws.receive_json()
        ws.receive_json()
        assert snapshot(turn(ws, 'Teach me slope'))['question']
        wrong = turn(ws, 'By one.')
        assert snapshot(wrong)['outcome'] == 'incorrect'
        assert snapshot(wrong)['strategy'] == 'correct_misconception'
        assert {'intercept', 'point', 'rise', 'run'} <= {e.get('id') for e in wrong}
        assert not any(e.get('action') == 'clear' for e in wrong)
        assert snapshot(turn(ws, 'By two.'))['outcome'] == 'correct'
        deeper = turn(ws, 'Go deeper and explain it mathematically')
        assert snapshot(deeper)['strategy'] == 'deepen'
        assert snapshot(deeper)['topic'] == 'Linear functions'


def test_physics_misconception_preserves_the_box():
    with TestClient(app).websocket_connect('/ws/lesson?mode=demo&topic=Forces+on+a+box&level=intermediate') as ws:
        ws.receive_json()
        ws.receive_json()
        turn(ws, 'Explain the forces')
        result = turn(ws, 'Any push must make the box move.')
        assert snapshot(result)['strategy'] == 'correct_misconception'
        assert any(e.get('id') == 'friction' and e.get('element', {}).get('x2', 0) < 0 for e in result)
        assert not any(e.get('action') == 'clear' for e in result)


def test_evaluation_requires_observation_and_clarification_keeps_the_check():
    state = TeachingSession('Slope')
    state.apply({'strategy': 'check_understanding', 'question': 'What is the rise?'}, {})
    for invalid in ({'strategy': 'recap', 'outcome': 'correct'},
                    {'strategy': 'demonstrate', 'board_ids': ['missing']},
                    {'strategy': 'quiz_forever'}, {'strategy': 'recap', 'level': 'advanced'}):
        with pytest.raises(ValueError):
            state.apply(invalid, {})
    state.observe('Can you rephrase?')
    state.apply({'strategy': 'simplify', 'outcome': 'clarification'}, {})
    assert state.question == 'What is the rise?'
    state.observe('Two')
    state.apply({'strategy': 'recap', 'outcome': 'correct'}, {})
    assert state.question is None
    assert state.results[-1].response == 'Two'
    assert state.results[-1].outcome == 'correct'


def test_provider_speech_is_available_to_validated_teaching_tool():
    state = TeachingSession('Slope')
    state.apply({'strategy': 'check_understanding', 'question': 'How much does y increase?'}, {})
    ws, provider = AsyncMock(), AsyncMock()

    async def run():
        lock, board = asyncio.Lock(), LiveBoard()
        for text in ('By ', 'one.'):
            await handle_response(ws, lock, provider, types.LiveServerMessage(
                server_content=types.LiveServerContent(input_transcription=types.Transcription(text=text)),
            ), board, state)
        await handle_response(ws, lock, provider, types.LiveServerMessage(
            tool_call=types.LiveServerToolCall(function_calls=[types.FunctionCall(
                id='feedback', name='update_teaching_state',
                args={'strategy': 'correct_misconception', 'outcome': 'incorrect'},
            )]),
        ), board, state)

    asyncio.run(run())
    assert state.results[-1].response == 'By one.'
    assert state.results[-1].outcome == 'incorrect'
    assert ws.send_json.await_args.args[0]['outcome'] == 'incorrect'


def test_adaptive_request_blocks_clear_batches_without_mutating_board():
    state = TeachingSession('Slope')
    board = LiveBoard()
    board.apply('apply_board_operations', {'operations': [
        {'op': 'create', 'id': 'axes', 'kind': 'axes'},
    ]})
    state.observe("I didn't understand. Can you make it simpler?")
    with pytest.raises(ValueError, match='Keep the existing board'):
        board.apply('apply_board_operations', {'operations': [
            {'op': 'clear'}, {'op': 'create', 'id': 'other', 'kind': 'axes'},
        ]}, preserve=state.preserve_board)
    assert board.items == {'axes': 'draw:axes'} and board.revision == 1
    state.observe('Clear the board and switch topics.')
    board.apply('clear_board', {}, preserve=state.preserve_board)
    assert board.items == {}


def test_numeric_check_rejects_a_contradictory_model_assessment():
    state = TeachingSession('Slope')
    state.apply({'strategy': 'check_understanding', 'question': 'How much does y increase?',
                 'expected_number': 2}, {})
    state.observe('By one.')
    with pytest.raises(ValueError, match='must be marked incorrect'):
        state.apply({'strategy': 'check_understanding', 'outcome': 'correct'}, {})
    assert state.question and state.outcome is None and not state.results
    state.apply({'strategy': 'correct_misconception', 'outcome': 'incorrect'}, {})
    assert state.results[-1].response == 'By one.'
