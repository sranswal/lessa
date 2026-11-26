import asyncio
from unittest.mock import AsyncMock

import pytest
from google.genai import types

from app.board_operations import apply_operations
from app.main import LiveBoard, handle_response


def create(kind, **fields):
    return {'op': 'create', 'id': kind, 'kind': kind, **fields}


@pytest.mark.parametrize('command', [
    create('line', x=-2, y=0, x2=2, y2=0),
    create('arrow', x=0, y=-1, x2=0, y2=3),
    create('rectangle', x=-2, y=-1, width=4, height=2),
    create('circle', x=0, y=1, radius=0.2),
    create('polygon', points=[0, 0, 3, 0, 0, 4]),
    create('label', x=0, y=0, text='Origin'),
    create('math', x=0, y=0, text='a² + b² = c²'),
    create('axes'),
    create('linear_plot', slope=-2, intercept=1),
])
def test_supported_primitives_use_one_wire_action(command):
    items, events = apply_operations({}, {'operations': [command]})
    assert items[command['id']] == f"draw:{command['kind']}"
    assert events[0].action == 'draw'
    assert events[0].element['kind'] == command['kind']


@pytest.mark.parametrize('command', [
    create('axes', x=1),
    create('image'),
    create('line', x=9, y=0, x2=1, y2=0),
    create('line', x=0, y=0, x2=0, y2=0),
    create('arrow', x=True, y=0, x2=1, y2=0),
    create('rectangle', x=7, y=0, width=2, height=1),
    create('circle', x=0, y=0, radius=0),
    create('polygon', points=[0, 0, 1, 1, 2, 2]),
    create('linear_plot', slope=float('nan'), intercept=0),
    create('linear_plot', slope='2', intercept=0),
    create('label', x=0, y=0, text=''),
    {'op': 'highlight', 'id': 'x', 'enabled': 'true'},
    {'op': 'clear', 'id': 'x'},
])
def test_malformed_primitives_are_rejected(command):
    with pytest.raises(ValueError):
        apply_operations({}, {'operations': [command]})


def test_batch_is_ordered_and_updates_remove_and_clear_are_validated():
    original = {'axes': 'draw:axes'}
    plot = create('linear_plot', slope=2, intercept=1)
    update = {**plot, 'op': 'update', 'slope': -2}
    items, events = apply_operations(original, {'operations': [
        plot, update, {'op': 'highlight', 'id': plot['id']},
        {'op': 'remove', 'id': plot['id']},
    ]})
    assert items == original == {'axes': 'draw:axes'}
    assert [event.action for event in events] == ['draw', 'draw', 'emphasis', 'remove']
    assert events[1].element['slope'] == -2
    assert apply_operations(items, {'operations': [{'op': 'clear'}]})[0] == {}
    for commands in ([plot, plot], [plot, {'op': 'remove', 'id': 'missing'}],
                     [update], [plot] * 17):
        with pytest.raises(ValueError):
            apply_operations(original, {'operations': commands})
        assert original == {'axes': 'draw:axes'}


def test_live_duplicate_call_reuses_result_without_emitting_new_revisions():
    board = LiveBoard()
    ws, session = AsyncMock(), AsyncMock()
    response = types.LiveServerMessage(tool_call=types.LiveServerToolCall(function_calls=[
        types.FunctionCall(id='retry', name='apply_board_operations', args={
            'operations': [create('axes'), create('linear_plot', slope=2, intercept=1)],
        }),
    ]))

    async def relay_twice():
        lock = asyncio.Lock()
        await handle_response(ws, lock, session, response, board)
        await handle_response(ws, lock, session, response, board)

    asyncio.run(relay_twice())
    assert [call.args[0]['revision'] for call in ws.send_json.await_args_list] == [1, 2]
    replies = [call.kwargs['function_responses'][0].response
               for call in session.send_tool_response.await_args_list]
    assert replies == [{'ok': True, 'revision': 2}] * 2


def test_invalid_live_batch_returns_actionable_feedback_without_relaying_elements():
    board = LiveBoard()
    ws, session = AsyncMock(), AsyncMock()
    response = types.LiveServerMessage(tool_call=types.LiveServerToolCall(function_calls=[
        types.FunctionCall(id='missing-id', name='apply_board_operations', args={
            'operations': [create('axes'), {'op': 'create', 'kind': 'axes'}],
        }),
    ]))
    asyncio.run(handle_response(ws, asyncio.Lock(), session, response, board))
    ws.send_json.assert_not_awaited()
    error = session.send_tool_response.await_args.kwargs['function_responses'][0].response
    assert error['ok'] is False
    assert 'Operation 2' in error['error'] and 'id is required' in error['error']
    assert board.items == {} and board.revision == 0
