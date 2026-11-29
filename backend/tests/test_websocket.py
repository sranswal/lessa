import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(autouse=True)
def demo_mode(monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'true')


def read_turn(ws):
    events = []
    while True:
        item = ws.receive_json()
        if item['type'] == 'turn_complete':
            return events
        events.append(item)


def test_health():
    assert TestClient(app).get('/health').json()['status'] == 'ok'


def test_new_turn_cancels_pending_scripted_delivery():
    with TestClient(app).websocket_connect('/ws/lesson') as ws:
        ws.receive_json()
        ws.send_json({'type': 'user_text', 'text': 'Explain Pythagoras', 'turn_id': 1})
        assert ws.receive_json()['type'] == 'turn_started'
        assert ws.receive_json()['turn_id'] == 1
        ws.send_json({'type': 'user_text', 'text': 'Explain more simply', 'turn_id': 2})
        while ws.receive_json()['type'] != 'turn_started':
            pass
        events = read_turn(ws)
        assert events and all(event['turn_id'] == 2 for event in events)
        ws.send_json({'type': 'user_text', 'text': 'Duplicate', 'turn_id': 2})
        assert ws.receive_json()['type'] == 'error'


def test_demo_draws_triangle_and_explains():
    with TestClient(app).websocket_connect('/ws/lesson?topic=Pythagorean%20theorem') as ws:
        initial = ws.receive_json()
        assert initial['type'] == 'connected'
        assert initial['mode'] == 'demo'
        ws.send_json({'type': 'user_text', 'text': 'Explain Pythagoras'})
        events = read_turn(ws)
        assert [e['action'] for e in events if e['type'] == 'whiteboard'] == [
            'clear', 'heading', 'triangle', 'equation', 'highlight', 'equation',
        ]
        assert events[3]['text'] == 'a² + b² = c²'
        assert events[-1]['type'] == 'assistant_transcript'
        ws.send_json({'type': 'user_text', 'text': 'Why is the hypotenuse longest?'})
        followup = read_turn(ws)
        assert [e.get('action') for e in followup] == ['highlight', 'note', None]
        assert followup[0]['side'] == 'c'


def test_malformed_requests_keep_connection_open():
    with TestClient(app).websocket_connect('/ws/lesson') as ws:
        ws.receive_json()
        ws.send_text('{')
        assert ws.receive_json()['type'] == 'error'
        ws.send_json([])
        assert ws.receive_json()['type'] == 'error'
        ws.send_json({'type': 'user_text', 'text': 42})
        assert ws.receive_json()['type'] == 'error'
        ws.send_json({'type': 'ping'})
        assert ws.receive_json() == {'type': 'pong'}


def test_missing_live_key_closes_session(monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    with TestClient(app).websocket_connect('/ws/lesson') as ws:
        assert ws.receive_json()['type'] == 'error'
        assert ws.receive()['code'] == 1011


def test_demo_selection_needs_no_key_even_when_live_is_enabled(monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    client = TestClient(app)
    with client.websocket_connect('/ws/lesson?mode=demo') as ws:
        previous = ws.receive_json()['session_id']
    with client.websocket_connect('/ws/lesson?mode=demo') as ws:
        assert ws.receive_json()['session_id'] != previous


def test_demo_backend_rejects_explicit_live_request():
    with TestClient(app).websocket_connect('/ws/lesson?mode=live') as ws:
        assert 'DEMO_MODE=false' in ws.receive_json()['message']
        assert ws.receive()['code'] == 1008


def test_live_provider_failure_is_reported_without_leaking_details(monkeypatch):
    from google import genai

    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.setenv('GEMINI_API_KEY', 'test-key')

    def fail(*args, **kwargs):
        raise RuntimeError('private provider detail')

    monkeypatch.setattr(genai, 'Client', fail)
    with TestClient(app).websocket_connect('/ws/lesson?mode=live') as ws:
        assert ws.receive_json()['message'].startswith('Live session failed')
        assert ws.receive()['code'] == 1011


@pytest.mark.parametrize('topic,initial,followup,retained,added', [
    ('Linear functions', 'Explain the graph of y = 2x + 1.', 'What if the slope becomes negative?', 'axes', 'negative'),
    ('Forces on a box', 'Explain forces on a box resting on a table.', 'What if I push it to the right?', 'box', 'push'),
])
def test_demo_scenarios_share_the_board_protocol(topic, initial, followup, retained, added):
    from urllib.parse import urlencode

    query = urlencode({'topic': topic, 'mode': 'demo'})
    with TestClient(app).websocket_connect(f'/ws/lesson?{query}') as ws:
        assert ws.receive_json()['mode'] == 'demo'
        ws.send_json({'type': 'user_text', 'text': initial})
        first = [event for event in read_turn(ws) if event['type'] == 'whiteboard']
        assert all(event['action'] == 'draw' for event in first)
        assert retained in [event['id'] for event in first]
        ws.send_json({'type': 'user_text', 'text': followup})
        second = [event for event in read_turn(ws) if event['type'] == 'whiteboard']
        assert added in [event['id'] for event in second]
        assert not any(event['action'] == 'clear' for event in second)
        assert [event['revision'] for event in first + second] == list(range(1, len(first + second) + 1))
        ws.send_json({'type': 'user_text', 'text': 'Clear the board'})
        assert read_turn(ws)[0]['action'] == 'clear'
