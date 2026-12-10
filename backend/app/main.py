"""Lessa Sprint 01: Flutter WS <-> FastAPI <-> Gemini Live + typed board tools."""
import asyncio
import base64
import binascii
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import get_args

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from .adaptive_demo import OBJECTIVES, adaptive_demo
from .runtime_policy import scripted_teaching
from .avatar import close_avatar_sessions, router as avatar_router
from . import curriculum, learner
from .board import BOARD_TOOLS, HighlightEvent, tool_to_board_events, validate_targets
from .board_operations import OPERATION_TOOL, apply_operations
from .demo import SCENARIOS, clears_board, demo_drawing, scripted_demo
from .teacher import teacher_prompt
from .teaching import Level, TEACHING_TOOL, TeachingSession
from .teacher_studio import router as studio_router
from .workspace import ACTIVE_RUNS, LessonRun, db, initialize, owned_thread, postgres_url, router, student_for_token

backend_dir = Path(__file__).resolve().parents[1]
config_path = backend_dir / '.env'
load_dotenv(config_path if config_path.is_file() else backend_dir.parent / '.env')
from . import identity

logging.basicConfig(level=logging.INFO)
log = logging.getLogger('lessa')

@asynccontextmanager
async def lifespan(app):
    try:
        identity.validate_configuration()
        initialize()
        yield
    finally:
        await close_avatar_sessions()
        if postgres_url():
            from .postgres import close_pool
            close_pool()


allowed_origins = [
    origin.strip()
    for origin in os.getenv('LESSA_ALLOWED_ORIGINS', '').split(',')
    if origin.strip()
]

app = FastAPI(title='Lessa API', version='0.1.0', lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=None if allowed_origins else r'https?://(?:localhost|127\.0\.0\.1)(?::\d+)?',
    allow_methods=['GET', 'POST', 'PATCH', 'PUT', 'DELETE'],
    allow_headers=['Authorization', 'Content-Type'],
)
app.include_router(router)
app.include_router(avatar_router)
app.include_router(studio_router)
app.include_router(identity.router)


@app.middleware('http')
async def managed_cache_policy(request, call_next):
    response = await call_next(request)
    if identity.managed() and request.url.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith('/api/auth/'):
        return JSONResponse({'detail': 'Check the entered values and try again.'}, status_code=422,
                            headers={'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'})
    if request.url.path == '/api/demo/sign-in':
        return JSONResponse({'detail': 'Enter an email address and password.'}, status_code=422)
    return await request_validation_exception_handler(request, exc)


@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'lessa', 'storage': 'postgresql' if postgres_url() else 'sqlite',
            'demo_mode': os.getenv('DEMO_MODE', 'true').lower() == 'true'}


async def send_safe(ws: WebSocket, lock: asyncio.Lock, payload: dict):
    async with lock:
        await ws.send_json(payload)


async def receive_event(ws: WebSocket, lock: asyncio.Lock) -> dict:
    while True:
        try:
            event = await ws.receive_json()
        except (json.JSONDecodeError, KeyError):
            event = None
        if isinstance(event, dict):
            return event
        await send_safe(ws, lock, {'type': 'error', 'message': 'Expected a JSON object'})


async def ready(ws, lock, teaching, mode, run):
    payload = {'type': 'connected', 'mode': mode, 'session_id': teaching.id}
    if run is not None:
        payload['board'] = run.board
        payload['learner'] = run.learner
        payload['teacher'] = run.teacher.public()
    await send_safe(ws, lock, payload)
    if teaching.visible:
        await send_safe(ws, lock, teaching_snapshot(teaching, run))


def teaching_snapshot(teaching, run):
    snapshot = teaching.snapshot()
    if run is not None:
        snapshot['learner'] = run.learner
    return snapshot


async def serve_demo(ws: WebSocket, lock: asyncio.Lock, teaching: TeachingSession, run=None):
    """Demo only: text triggers board events. Microphone requires Gemini mode."""
    await ready(ws, lock, teaching, 'demo', run)
    topic = teaching.topic
    items = run.board_items() if run else {}
    has_triangle = items.get('right-triangle') == 'triangle'
    revision = run.board['revision'] if run else 0
    scenario = SCENARIOS.get(topic)
    guided_question = None
    delivery = None
    last_turn = 0
    saved_check = next((check for check in reversed(run.context.get('checks', []))
                        if check['outcome'] == 'incorrect'), None) if run else None
    while True:
        try:
            event = await receive_event(ws, lock)
        except BaseException:
            if delivery is not None:
                delivery.cancel()
                await asyncio.gather(delivery, return_exceptions=True)
            raise
        match event.get('type'):
            case 'user_text':
                text = event.get('text')
                if not isinstance(text, str) or not text.strip() or len(text) > 1500:
                    await send_safe(ws, lock, {'type': 'error', 'message': 'Expected a question of 1–1500 characters'})
                    continue
                owner = event.get('turn_id')
                if owner is not None and (type(owner) is not int or owner <= last_turn):
                    await send_safe(ws, lock, {'type': 'error', 'message': 'Expected an increasing integer turn_id'})
                    continue
                if delivery is not None:
                    delivery.cancel()
                    await asyncio.gather(delivery, return_exceptions=True)
                if owner is not None:
                    last_turn = owner
                    await send_safe(ws, lock, {'type': 'turn_started', 'turn_id': owner,
                                              'board': run.board if run else None})
                teaching.observe(text)
                is_guided = run and text.strip() == learner.GUIDED_REQUEST and run.refresh_learner()
                guided_answer = None
                is_redirect = any(word in text.casefold() for word in ('simpler','deeper','test my understanding'))
                if guided_question and not is_guided and not is_redirect and not clears_board(text.strip()):
                    answer, reasoning = learner.split_response(text)
                    guided_answer = learner.evaluate(guided_question, answer, reasoning)
                elif is_redirect:
                    guided_question = None
                prefix = []
                required = {
                    'algebra': {'axes': 'draw:axes', 'intercept': 'draw:circle', 'point': 'draw:circle'},
                    'physics': {'box': 'draw:rectangle', 'normal': 'draw:arrow', 'weight': 'draw:arrow'},
                }
                if scenario and items and any(items.get(key) != kind for key, kind in required[scenario].items()):
                    # A Live diagram may not use the scripted scenario's element IDs.
                    prefix = [{'type': 'whiteboard', 'version': 1, 'action': 'clear'}]
                    items.clear()
                opening = not items
                adaptive = None if is_guided or guided_answer else adaptive_demo(teaching, scenario, items, text.strip())
                if guided_answer:
                    outcome, _, category, explanation = guided_answer
                    teaching.apply({'strategy':'recap' if outcome=='correct' else 'correct_misconception',
                                    'outcome':outcome}, items)
                    feedback = learner.LABELS[category] + '. ' if category else ''
                    if outcome=='unclear':
                        feedback = 'I could not score that answer. '
                    payloads = [{'type':'assistant_transcript','text':feedback + explanation},
                                {'type':'turn_complete'}]
                    guided_question = None
                elif is_guided and items:
                    board_steps = [HighlightEvent(id='right-triangle',side='c').model_dump()] if has_triangle else []
                    payloads = board_steps + [{'type':'assistant_transcript','text':''},{'type':'turn_complete'}]
                elif adaptive is not None:
                    items, payloads = adaptive
                elif scenario and not clears_board(text.strip()):
                    items, payloads = demo_drawing(scenario, items)
                    update = {'strategy': 'demonstrate', 'objective': OBJECTIVES[scenario]}
                    if opening and scenario == 'algebra' and teaching.visible:
                        question = 'If x increases by one, how much does y increase?'
                        update['question'] = question
                        update['expected_number'] = 2
                        payloads[-2]['text'] += ' ' + question
                    teaching.apply(update, items)
                else:
                    payloads = scripted_demo(topic, text.strip(), has_triangle=has_triangle)
                    teaching.apply({'strategy': 'demonstrate', 'objective': OBJECTIVES[scenario]}, items)
                if opening and not clears_board(text.strip()) and teaching.level != 'beginner':
                    detail = {
                        'algebra': 'For a linear function, the ratio Δy/Δx is constant on every interval.',
                        'physics': 'Newton’s second law gives ΣF = ma. At equilibrium, each component of the net force is zero.',
                        None: 'Since squaring is increasing for positive lengths, c² > a² and c² > b² imply c exceeds both legs.',
                    }[scenario]
                    if teaching.level == 'intermediate':
                        detail = {
                            'algebra': 'Compute the slope as (3 − 1) / (1 − 0).',
                            'physics': 'The normal force N equals the weight mg in this example.',
                            None: 'To find c, take the positive square root of a² + b².',
                        }[scenario]
                    payloads[-2]['text'] = detail + ' ' + payloads[-2]['text']
                if saved_check and not clears_board(text.strip()):
                    payloads[-2]['text'] = (
                        f"Let's revisit your earlier check: {saved_check['question']} "
                        + payloads[-2]['text']
                    )
                    saved_check = None
                for payload in prefix + payloads:
                    if payload.get('action') == 'clear':
                        has_triangle = False
                        if payload not in prefix:
                            items.clear()
                        teaching.board_ids.clear()
                        teaching.question = None
                        teaching.expected_number = None
                    elif payload.get('action') == 'triangle':
                        has_triangle = True
                    if payload['type'] == 'whiteboard':
                        if payload.get('id') and payload['action'] in ('triangle', 'heading', 'note', 'equation'):
                            items[payload['id']] = payload['action']
                        revision += 1
                        payload['revision'] = revision
                if is_guided:
                    decision = is_guided['decision']
                    guided_question = learner.BANK[is_guided['question']['id']]
                    teaching.apply({'strategy':'check_understanding','question':guided_question['prompt'],
                                    'objective':decision['title']}, items)
                    payloads[-2]['text'] = (
                        learner.VISUAL_CUES.get(decision['concept_id'], 'Try this curriculum example.') + ' ' + guided_question['prompt']
                        + ' Include your reasoning after “because”.'
                    )
                elif clears_board(text.strip()):
                    guided_question = None
                if run:
                    run.save_board([p for p in prefix + payloads if p['type'] == 'whiteboard'])
                    run.student = text
                    run.tutor = payloads[-2]['text']
                    run.finish_turn(teaching)
                snapshot = teaching_snapshot(teaching, run) if teaching.visible else None
                async def deliver(events, state, turn):
                    metadata = {'turn_id': turn} if turn is not None else {}
                    for payload in events:
                        if payload['type'] == 'turn_complete' and state:
                            await send_safe(ws, lock, {**state, **metadata})
                        await send_safe(ws, lock, {**payload, **metadata})
                        if payload['type'] == 'whiteboard':
                            await asyncio.sleep(0.28)
                delivery = asyncio.create_task(deliver(prefix + payloads, snapshot, owner))
            case 'audio_chunk' | 'audio_end':
                await send_safe(ws, lock, {'type': 'error', 'message': 'Demo mode supports typed questions only. Set DEMO_MODE=false and add GEMINI_API_KEY for live voice.'})
            case 'ping':
                await send_safe(ws, lock, {'type': 'pong'})
            case 'end_lesson' if run:
                if delivery is not None:
                    delivery.cancel()
                    await asyncio.gather(delivery, return_exceptions=True)
                run.requested_end = True
                return
            case _:
                await send_safe(ws, lock, {'type': 'error', 'message': 'Unsupported message type'})


LINE_GRAPH_TOOL = {
    'name': 'plot_linear_function',
    'description': 'Draw Cartesian axes and the line y = slope*x + intercept. Rearrange x = y as y = x.',
    'parameters': {
        'type': 'OBJECT',
        'required': ['slope', 'intercept'],
        'properties': {'slope': {'type': 'NUMBER'}, 'intercept': {'type': 'NUMBER'}},
    },
}


class LiveBoard:
    def __init__(self, run=None):
        self.items: dict[str, str] = run.board_items() if run else {}
        self.revision = run.board['revision'] if run else 0
        self.call_results: dict[str, dict] = {}
        self.cancelled_response = False

    def free_id(self, base, reuse_kind=None):
        candidate = base
        suffix = 2
        while candidate in self.items and self.items[candidate] != reuse_kind:
            candidate = f'{base}-{suffix}'
            suffix += 1
        return candidate

    def apply(self, name, args, *, preserve=False):
        if name == LINE_GRAPH_TOOL['name']:
            operations = []
            if 'draw:axes' not in self.items.values():
                operations.append({'op': 'create', 'id': self.free_id('cartesian-axes'), 'kind': 'axes'})
            line_id = self.free_id('current-linear-graph', reuse_kind='draw:linear_plot')
            operations.append({
                'op': 'update' if line_id in self.items else 'create',
                'id': line_id,
                'kind': 'linear_plot', 'slope': args.get('slope'), 'intercept': args.get('intercept'),
            })
            updated, events = apply_operations(self.items, {'operations': operations})
        elif name == OPERATION_TOOL['name']:
            updated, events = apply_operations(self.items, args)
        else:
            events = tool_to_board_events(name, args)
            updated = validate_targets(self.items, events)
        if preserve and any(event.action == 'clear' for event in events):
            raise ValueError('Keep the existing board during clarification or a comprehension check; update or highlight its items')
        self.items = updated
        payloads = []
        for event in events:
            self.revision += 1
            payloads.append({**event.model_dump(), 'revision': self.revision})
        return payloads


async def handle_response(ws: WebSocket, lock: asyncio.Lock, session, response, board=None, teaching=None, run=None):
    from google.genai import types
    content = response.server_content
    # Learner speech remains valid even while obsolete teacher output is draining.
    if content and content.input_transcription and content.input_transcription.text:
        if run:
            run.spoken = (run.spoken + content.input_transcription.text)[:12000]
        if teaching is not None:
            teaching.speech = (teaching.speech + content.input_transcription.text)[:500]
        await send_safe(ws, lock, {'type': 'student_transcript', 'text': content.input_transcription.text})
    # A provider interruption cancels the entire response, including tools and
    # transcript fragments delivered alongside or after the interruption.
    # Gemini has no application turn ID here; its turn_complete is the boundary.
    if content and content.interrupted:
        if board is not None:
            board.cancelled_response = True
        if run:
            run.tutor = ''
        await send_safe(ws, lock, {'type': 'interrupted'})
    if (content and content.interrupted) or (board is not None and board.cancelled_response):
        if content and content.turn_complete:
            if run:
                run.finish_turn(teaching, interrupted=True)
            if board is not None:
                board.cancelled_response = False
        if response.tool_call:
            await session.send_tool_response(function_responses=[
                types.FunctionResponse(id=call.id, name=call.name,
                                       response={'ok': False, 'error': 'Response cancelled'})
                for call in response.tool_call.function_calls or []
            ])
        return
    if content:
        if teaching is not None and (
            (content.input_transcription and content.input_transcription.finished)
            or content.output_transcription or content.turn_complete
        ):
            teaching.finish_speech()
        if content.input_transcription and content.input_transcription.finished and not content.interrupted:
            await send_safe(ws, lock, {'type': 'thinking'})
        if content.output_transcription and content.output_transcription.text:
            if run:
                run.tutor = (run.tutor + content.output_transcription.text)[:12000]
            await send_safe(ws, lock, {'type': 'assistant_transcript', 'text': content.output_transcription.text})
        if content.model_turn and not content.interrupted:
            for part in content.model_turn.parts or []:
                if part.inline_data and part.inline_data.data:
                    await send_safe(ws, lock, {
                        'type': 'audio_out', 'data': base64.b64encode(part.inline_data.data).decode('ascii'),
                        'sample_rate': 24000,
                    })
        if content.turn_complete:
            if run:
                run.finish_turn(teaching, interrupted=content.interrupted)
            await send_safe(ws, lock, {'type': 'turn_complete'})

    if response.tool_call:
        board = board if board is not None else LiveBoard()
        replies = []
        for call in response.tool_call.function_calls or []:
            result = board.call_results.get(call.id)
            if result is None:
                try:
                    if teaching is not None:
                        teaching.finish_speech()
                    if call.name == TEACHING_TOOL['name'] and teaching is not None:
                        teaching.apply(dict(call.args or {}), board.items)
                        if run and (call.args or {}).get('outcome'):
                            with db() as conn:
                                run.record_checks(conn, teaching)
                        if teaching.visible:
                            await send_safe(ws, lock, teaching_snapshot(teaching, run))
                        result = {'ok': True, 'active_question': teaching.question}
                    else:
                        payloads = board.apply(
                            call.name, dict(call.args or {}), preserve=teaching is not None and teaching.preserve_board,
                        )
                        if run:
                            run.save_board(payloads)
                        if teaching is not None:
                            teaching.board_ids = [item for item in teaching.board_ids if item in board.items]
                        log.info('Board tool accepted: actions=%s', [payload['action'] for payload in payloads])
                        for payload in payloads:
                            await send_safe(ws, lock, payload)
                        result = {'ok': True, 'revision': board.revision}
                except ValidationError as exc:
                    first = exc.errors(include_url=False, include_input=False, include_context=False)[0]
                    operation = next((part + 1 for part in first['loc'] if isinstance(part, int)), None)
                    reason = first['msg']
                    if operation is not None:
                        reason = f'Operation {operation}: {reason}'
                    log.info('Lesson tool rejected: %s', first['type'])
                    result = {'ok': False, 'error': reason}
                except ValueError as exc:
                    # Board state validation emits fixed messages without user arguments.
                    log.info('Lesson tool rejected: invalid operation or state')
                    result = {'ok': False, 'error': str(exc)}
                except TypeError:
                    log.info('Board tool rejected: invalid arguments')
                    result = {'ok': False, 'error': 'Invalid whiteboard arguments'}
                if call.id:
                    board.call_results[call.id] = result
                    if len(board.call_results) > 128:
                        del board.call_results[next(iter(board.call_results))]
            replies.append(types.FunctionResponse(id=call.id, name=call.name, response=result))
        if replies:
            await session.send_tool_response(function_responses=replies)


async def serve_gemini(ws: WebSocket, lock: asyncio.Lock, teaching: TeachingSession, run=None):
    from google import genai
    from google.genai import types
    key = os.getenv('GEMINI_API_KEY')
    if not key:
        await send_safe(ws, lock, {'type': 'error', 'message': 'Missing GEMINI_API_KEY in the backend environment'})
        await ws.close(code=1011)
        return

    model = os.getenv('GEMINI_MODEL', 'gemini-3.8-live')
    config = {
        'response_modalities': ['AUDIO'],
        'system_instruction': teacher_prompt(
            teaching.topic, teaching.level, run.context if run else None, run.board_items() if run else None,
            run.learner if run else None, run.teacher if run else None, run.open_subject if run else False,
        ),
        'input_audio_transcription': {},
        'output_audio_transcription': {},
        'tools': [{'function_declarations': [*BOARD_TOOLS[0]['function_declarations'], OPERATION_TOOL, LINE_GRAPH_TOOL, TEACHING_TOOL]}],
    }
    if run:
        config['speech_config'] = {'voice_config': {'prebuilt_voice_config': {'voice_name': run.teacher.voice}}}
    client = None
    try:
        client = genai.Client(api_key=key, http_options={'api_version': 'v1beta'})
        async with client.aio.live.connect(model=model, config=config) as session:
            await ready(ws, lock, teaching, 'gemini', run)
            log.info('Gemini session opened')

            async def client_to_gemini():
                capturing = False
                greeted = False
                while True:
                    incoming = await receive_event(ws, lock)
                    kind = incoming.get('type')
                    if kind == 'start_greeting':
                        if run and not greeted and not run.tutor and not run.student:
                            greeted = True
                            if any(message['role'] == 'student'
                                   for message in run.context.get('recent_messages', [])):
                                welcome = 'Welcome them back to this conversation. Invite them to pick up or redirect.'
                            elif run.context.get('recent_subject_classes'):
                                welcome = ('Welcome them back to your classroom. Mention the last topic only '
                                           'if supported by the saved class records. Offer to continue or switch.')
                            else:
                                welcome = 'Introduce yourself by name and invite any question in your subject.'
                            await session.send_realtime_input(text=(
                                'System classroom start signal. Respond now with audible speech only. Give a brief '
                                f'friendly greeting. {welcome} '
                                'The learner has not spoken. For this greeting, skip all tools and assessment; '
                                'start teaching and drawing after the learner responds.'
                            ))
                    elif kind == 'voice_check':
                        context = run.refresh_learner() if run else None
                        if context and context.get('question'):
                            await session.send_realtime_input(text=(
                                learner.VOICE_CHECK_REQUEST
                                + '\nRegister this exact bank question with update_teaching_state before speaking. '
                                'Ask for the reasoning and wait for the response. Do not give the answer. '
                                + json.dumps(context)
                            ))
                        else:
                            await send_safe(ws, lock, {'type': 'error', 'message': 'No scored check is available for this topic.'})
                    elif kind == 'user_text':
                        text = incoming.get('text')
                        if isinstance(text, str) and text.strip() and len(text) <= 1500:
                            if run:
                                if run.student or run.spoken:
                                    run.finish_turn(teaching, interrupted=True)
                                run.student = text
                            teaching.finish_speech()
                            teaching.observe(text)
                            context = run.refresh_learner() if run and text.strip() == learner.GUIDED_REQUEST else None
                            message = text.strip()
                            if context:
                                message += '\nLessa workspace learning recommendation: ' + json.dumps(context)
                            await session.send_realtime_input(text=message)
                        else:
                            await send_safe(ws, lock, {'type': 'error', 'message': 'Expected a question of 1–1500 characters'})
                    elif kind == 'audio_chunk':
                        encoded = incoming.get('data', '')
                        if not isinstance(encoded, str) or len(encoded) > 120_000:
                            await send_safe(ws, lock, {'type': 'error', 'message': 'Invalid audio chunk'})
                            continue
                        try:
                            pcm = base64.b64decode(encoded, validate=True)
                        except (binascii.Error, ValueError):
                            continue
                        if pcm and len(pcm) % 2 == 0:
                            if not capturing:
                                capturing = True
                                log.info('Microphone stream started')
                            await session.send_realtime_input(audio=types.Blob(data=pcm, mime_type='audio/pcm;rate=16000'))
                    elif kind == 'audio_end':
                        capturing = False
                        log.info('Microphone stream ended')
                        await session.send_realtime_input(audio_stream_end=True)
                    elif kind == 'ping':
                        await send_safe(ws, lock, {'type': 'pong'})
                    elif kind == 'end_lesson' and run:
                        run.requested_end = True
                        return
                    else:
                        await send_safe(ws, lock, {'type': 'error', 'message': 'Unsupported message type'})

            async def gemini_to_client():
                board = LiveBoard(run)
                # Gemini receive() is turn-scoped in some SDK releases; re-enter after completion.
                while True:
                    async for response in session.receive():
                        await handle_response(ws, lock, session, response, board, teaching, run)
                    # The SDK may end an interrupted receive iterator without a
                    # separate terminal packet. Its end is also a turn boundary.
                    board.cancelled_response = False

            tasks = [asyncio.create_task(client_to_gemini()), asyncio.create_task(gemini_to_client())]
            try:
                done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for task in done:
                    task.result()
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
    except WebSocketDisconnect:
        pass
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        log.error('Gemini Live bridge failed (%s)', type(exc).__name__)
        try:
            await send_safe(ws, lock, {'type': 'error', 'message': 'Live session failed. Check server logs, credentials, and model access.'})
            await ws.close(code=1011)
        except (WebSocketDisconnect, RuntimeError, OSError):
            pass
    finally:
        if client is not None:
            await client.aio.aclose()
            log.info('Gemini session closed')


async def gemini_text_turn(client, teaching, run, board, text, send_board):
    from google.genai import types

    with db() as conn:
        from .workspace import recent_messages
        history = recent_messages(conn, run.thread_id)
    contents = [
        types.Content(role='user' if m['role'] == 'student' else 'model',
                      parts=[types.Part.from_text(text=m['text'])]) for m in history
    ]
    contents.append(types.Content(role='user', parts=[types.Part.from_text(text=text)]))
    tools = [*BOARD_TOOLS[0]['function_declarations'], OPERATION_TOOL, LINE_GRAPH_TOOL]
    for _ in range(4):
        response = await client.aio.models.generate_content(
            model=os.getenv('GEMINI_TEXT_MODEL', 'gemini-3.5-flash-lite'),
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=teacher_prompt(teaching.topic, teaching.level, run.context,
                                                  board.items, run.learner, run.teacher, run.open_subject),
                tools=[{'function_declarations': tools}],
                automatic_function_calling={'disable': True},
            ),
        )
        calls = response.function_calls or []
        if not calls:
            if not response.text:
                raise ValueError('Empty provider response')
            return response.text
        contents.append(response.candidates[0].content)
        replies = []
        for call in calls:
            try:
                payloads = board.apply(call.name, dict(call.args or {}))
                run.save_board(payloads)
                for payload in payloads:
                    await send_board(payload)
                result = {'ok': True, 'revision': board.revision}
            except (ValueError, TypeError):
                result = {'ok': False, 'error': 'Invalid whiteboard operation. Use an explanation if needed.'}
            replies.append(types.Part.from_function_response(name=call.name, response=result))
        contents.append(types.Content(role='user', parts=replies))
    raise ValueError('Too many tool turns')


async def serve_chat(ws, lock, teaching, run, is_demo):
    owner = None
    last_turn = 0

    async def send_turn(payload):
        await send_safe(ws, lock, {**payload, **({'turn_id': owner} if owner is not None else {})})
    client = None
    if not is_demo:
        from google import genai
        key = os.getenv('GEMINI_API_KEY')
        if not key:
            await send_safe(ws, lock, {'type': 'error', 'message': 'Gemini is not configured.'})
            await ws.close(code=1011)
            return
        client = genai.Client(api_key=key)
    board = LiveBoard(run)
    async def send_board(payload):
        await send_turn(payload)

    await ready(ws, lock, teaching, 'demo' if is_demo else 'gemini', run)
    try:
        while True:
            event = await receive_event(ws, lock)
            kind, text = event.get('type'), event.get('text')
            if kind == 'end_lesson':
                run.requested_end = True
                return
            if kind == 'ping':
                await send_safe(ws, lock, {'type': 'pong'})
                continue
            if kind != 'user_text' or not isinstance(text, str) or not text.strip() or len(text) > 1500:
                await send_safe(ws, lock, {'type': 'error', 'message': 'Enter 1–1500 characters in Chat Mode.'})
                continue
            owner = event.get('turn_id')
            if owner is not None and (type(owner) is not int or owner <= last_turn):
                await send_safe(ws, lock, {'type': 'error', 'message': 'Expected an increasing integer turn_id'})
                continue
            if owner is not None:
                last_turn = owner
                await send_turn({'type': 'turn_started', 'board': run.board})
            run.student = text.strip()
            await send_turn({'type': 'thinking'})
            try:
                if client:
                    async with asyncio.timeout(45):
                        reply = await gemini_text_turn(client, teaching, run, board, run.student, send_board)
                elif run.open_subject:
                    if run.teacher.subject_id in ('math', 'physics'):
                        is_physics = run.teacher.subject_id == 'physics'
                        title = 'Forces on a box' if is_physics else 'Linear functions'
                        reply = f'Demo example · {title}. Open questions require Gemini-backed mode.'
                        if is_physics:
                            operations = [
                                {'op': 'create', 'id': 'box', 'kind': 'rectangle', 'x': -2, 'y': -1, 'width': 4, 'height': 2},
                                {'op': 'create', 'id': 'normal', 'kind': 'arrow', 'x': 0, 'y': 1, 'x2': 0, 'y2': 3, 'color': 'teal'},
                                {'op': 'create', 'id': 'normal-label', 'kind': 'label', 'x': 2, 'y': 3, 'text': 'Normal force'},
                                {'op': 'create', 'id': 'gravity', 'kind': 'arrow', 'x': 0, 'y': -1, 'x2': 0, 'y2': -3, 'color': 'orange'},
                                {'op': 'create', 'id': 'gravity-label', 'kind': 'label', 'x': 2, 'y': -3, 'text': 'Weight'},
                            ]
                            for operation in operations:
                                if operation['id'] in board.items:
                                    operation['op'] = 'update'
                            events = board.apply('apply_board_operations', {'operations': operations})
                        else:
                            events = board.apply('plot_linear_function', {'slope': 2, 'intercept': 1})
                        run.save_board(events)
                        for payload in events:
                            await send_board(payload)
                    else:
                        reply = f'{run.teacher.subject} conversation is ready. Open questions require Gemini-backed mode.'
                else:
                    chapter = curriculum.CHAPTER_BY_ID.get(run.chapter_id)
                    candidates = chapter['concepts'] if chapter else [
                        c for group in curriculum.CHAPTERS for c in group['concepts']
                    ]
                    selected = curriculum.CONCEPT_BY_ID.get(run.concept_id)
                    example = selected[1] if selected else next(
                        (c for c in candidates if c['title'].lower() in text.lower()), candidates[0])
                    reply = ('Demo worked example · ' + example['title'] + '\n'
                             + example['prompt'] + '\n' + example['explanation'])
                    events = board.apply('write_on_board', {'id': 'demo-worked-example',
                                                       'text': example['explanation']})
                    run.save_board(events)
                    for payload in events:
                        await send_board(payload)
                run.tutor = reply
                run.finish_turn(teaching)
                await send_turn({'type': 'assistant_transcript', 'text': reply})
            except Exception as exc:
                log.info('Chat turn failed (%s)', type(exc).__name__)
                run.finish_turn(teaching, interrupted=True)
                if client:
                    await send_safe(ws, lock, {'type': 'error', 'message': 'Gemini could not complete this turn. Try again or reopen the class to sync the board.'})
                else:
                    await send_safe(ws, lock, {'type': 'error', 'message': 'Demo could not complete this example.'})
            await send_turn({'type': 'turn_complete'})
    finally:
        if client:
            await client.aio.aclose()


@app.websocket('/ws/lesson')
async def lesson_ws(ws: WebSocket, topic: str = 'Pythagorean theorem', mode: str = 'auto',
                    level: str | None = None, thread_id: str | None = None,
                    interaction: str = 'voice'):
    managed = identity.managed()
    if ((managed and ws.headers.get('origin') != identity.origin())
            or (allowed_origins and ws.headers.get('origin') not in allowed_origins)):
        await ws.close(code=1008)
        return
    if managed:
        try:
            identity.admission(ws, 'lesson_socket')
        except HTTPException:
            await ws.close(code=1008)
            return
    protocols = ws.scope.get('subprotocols', [])
    thread = None
    browser_session = ws.cookies.get(identity.COOKIE)
    if thread_id is not None:
        token = next((p.removeprefix('session.') for p in protocols if p.startswith('session.')), None)
        student = await asyncio.to_thread(identity.session, browser_session) if managed else student_for_token(token)
        if (student is None or 'lessa.v1' not in protocols
                or managed and (not student['complete'] or student['role'] != 'student' or token)):
            await ws.close(code=1008)
            return
        try:
            with db() as conn:
                thread = owned_thread(conn, student['id'], thread_id)
                if thread['archived_at']:
                    raise HTTPException(409)
        except HTTPException:
            await ws.close(code=1008)
            return
        topic = thread['topic'] if mode == 'demo' or (mode == 'auto' and health()['demo_mode']) else thread['last_topic']
        level = level or thread['level']
    elif managed or allowed_origins or os.getenv('LESSA_ALLOW_LEGACY_WS', 'true').lower() != 'true':
        await ws.close(code=1008)
        return
    await ws.accept(subprotocol='lessa.v1' if thread else None)
    lock = asyncio.Lock()
    topic = topic.strip()[:120] or 'Pythagorean theorem'
    demo_only = scripted_teaching(managed)
    log.info('Lesson WebSocket opened')
    run = None
    try:
        if level is not None and level not in get_args(Level):
            await send_safe(ws, lock, {'type': 'error', 'message': 'Unknown learning level.'})
            await ws.close(code=1008)
            return
        teaching = TeachingSession(topic, level or 'beginner', visible=level is not None)
        if interaction not in ('voice', 'chat') or (interaction == 'chat' and thread is None):
            await send_safe(ws, lock, {'type': 'error', 'message': 'Chat Mode requires a saved conversation.'})
            await ws.close(code=1008)
        elif mode not in ('auto', 'demo', 'live'):
            await send_safe(ws, lock, {'type': 'error', 'message': 'Unknown lesson mode.'})
            await ws.close(code=1008)
        elif mode == 'live' and demo_only:
            await send_safe(ws, lock, {'type': 'error', 'message': 'This backend is in demo mode. Set DEMO_MODE=false to enable live lessons.'})
            await ws.close(code=1008)
        else:
            is_demo = mode == 'demo' or demo_only
            if thread:
                if thread_id in ACTIVE_RUNS:
                    await send_safe(ws, lock, {'type': 'error', 'message': 'This thread already has an open lesson.'})
                    await ws.close(code=1008)
                    return
                run = LessonRun(thread_id, teaching.id, 'demo' if is_demo else 'live')
                ACTIVE_RUNS[thread_id] = run.id
            if (interaction == 'chat' and (not is_demo or run.topic_id not in ('pythagoras', 'linear', 'forces'))
                    or is_demo and run and run.open_subject):
                lesson = serve_chat(ws, lock, teaching, run, is_demo)
            elif is_demo:
                lesson = serve_demo(ws, lock, teaching, run)
            else:
                lesson = serve_gemini(ws, lock, teaching, run)
            if managed:
                await authorized_lesson(ws, lock, lesson, browser_session)
            else:
                await lesson
    except WebSocketDisconnect:
        return
    finally:
        if run:
            try:
                run.close(teaching)
            finally:
                ACTIVE_RUNS.pop(thread_id, None)
            if run.requested_end:
                await send_safe(ws, lock, {'type': 'lesson_ended', 'session_id': run.id})
                await ws.close()
        log.info('Lesson WebSocket closed')


async def authorized_lesson(ws, lock, lesson, raw):
    async def supervise():
        while True:
            await asyncio.sleep(2)
            actor = await asyncio.to_thread(identity.session, raw)
            if not actor or not actor['complete'] or actor['role'] != 'student':
                return

    teaching_task = asyncio.create_task(lesson)
    guard = asyncio.create_task(supervise())
    try:
        done, _ = await asyncio.wait((teaching_task, guard), return_when=asyncio.FIRST_COMPLETED)
        if teaching_task in done:
            await teaching_task
        else:
            teaching_task.cancel()
            await asyncio.gather(teaching_task, return_exceptions=True)
            async with lock:
                await ws.close(code=1008)
    finally:
        for task in (guard, teaching_task):
            task.cancel()
        await asyncio.gather(guard, teaching_task, return_exceptions=True)
