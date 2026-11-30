import asyncio
from unittest.mock import AsyncMock

from google.genai import types

from app.main import handle_response


def test_live_tool_calls_relay_validated_events_and_reply_by_call_id():
    ws = AsyncMock()
    session = AsyncMock()
    response = types.LiveServerMessage(tool_call=types.LiveServerToolCall(
        function_calls=[
            types.FunctionCall(id='one', name='highlight_triangle_side', args={'side': 'c'}),
            types.FunctionCall(id='two', name='highlight_triangle_side', args={'side': 'invalid'}),
        ],
    ))

    asyncio.run(handle_response(ws, asyncio.Lock(), session, response))

    ws.send_json.assert_awaited_once()
    assert ws.send_json.await_args.args[0]['side'] == 'c'
    replies = session.send_tool_response.await_args.kwargs['function_responses']
    assert [(reply.id, reply.response['ok']) for reply in replies] == [
        ('one', True), ('two', False),
    ]


def test_live_interruption_drops_audio_from_the_same_message():
    ws = AsyncMock()
    session = AsyncMock()
    response = types.LiveServerMessage(server_content=types.LiveServerContent(
        interrupted=True,
        model_turn=types.Content(parts=[
            types.Part(inline_data=types.Blob(data=b'\x00\x00', mime_type='audio/pcm;rate=24000')),
        ]),
    ))

    asyncio.run(handle_response(ws, asyncio.Lock(), session, response))

    ws.send_json.assert_awaited_once_with({'type': 'interrupted'})


def test_live_linear_graph_draws_axes_and_updates_the_same_line():
    from app.main import LiveBoard

    board = LiveBoard()
    initial = board.apply('plot_linear_function', {'slope': 1, 'intercept': 0})
    assert [item['element']['kind'] for item in initial] == ['axes', 'linear_plot']
    assert initial[1]['element']['slope'] == 1
    assert initial[1]['element']['intercept'] == 0
    updated = board.apply('plot_linear_function', {'slope': -2, 'intercept': 3})
    assert len(updated) == 1 and updated[0]['id'] == initial[1]['id']
    assert updated[0]['element']['slope'] == -2
    assert board.revision == 3


def test_cancelled_provider_response_drops_late_output_until_terminal_boundary():
    from app.main import LiveBoard
    board = LiveBoard()
    ws, provider = AsyncMock(), AsyncMock()
    async def scenario():
        lock = asyncio.Lock()
        async def receive(**kwargs):
            await handle_response(ws, lock, provider, types.LiveServerMessage(**kwargs), board)
        for _ in range(2):
            await receive(server_content=types.LiveServerContent(interrupted=True,
                output_transcription=types.Transcription(text='obsolete caption')))
        ws.send_json.reset_mock()
        await receive(server_content=types.LiveServerContent(
            input_transcription=types.Transcription(text='Please explain again')))
        ws.send_json.assert_awaited_once_with({'type': 'student_transcript', 'text': 'Please explain again'})
        ws.send_json.reset_mock()
        await receive(server_content=types.LiveServerContent(
            output_transcription=types.Transcription(text='late caption'),
            model_turn=types.Content(parts=[types.Part(inline_data=types.Blob(data=b'\x00\x00'))])))
        await receive(tool_call=types.LiveServerToolCall(function_calls=[
            types.FunctionCall(id='late', name='plot_linear_function', args={'slope': 1, 'intercept': 0})]))
        await receive(server_content=types.LiveServerContent(turn_complete=True))
        ws.send_json.assert_not_awaited()
        assert board.revision == 0
        assert provider.send_tool_response.await_args.kwargs['function_responses'][0].response['ok'] is False
        await receive(server_content=types.LiveServerContent(output_transcription=types.Transcription(text='fresh')))
        ws.send_json.assert_awaited_once_with({'type': 'assistant_transcript', 'text': 'fresh'})
        assert not LiveBoard().cancelled_response
    asyncio.run(scenario())
