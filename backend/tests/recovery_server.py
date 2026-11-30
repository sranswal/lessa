"""Disposable loopback browser fixture. Never imported by production launchers.

The caller owns the temporary directory and process. Files arm deterministic
crash boundaries; no crash controls are exposed through HTTP.
"""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
import time

from cryptography.fernet import Fernet
import dotenv
import uvicorn

root = Path(sys.argv[1]).resolve()
port = int(sys.argv[2])
origin = f'http://127.0.0.1:{port}'
managed = '--demo' not in sys.argv[3:]
root.mkdir(parents=True, exist_ok=True)
key = root / 'session-key'
if not key.exists():
    key.write_text(Fernet.generate_key().decode())
dotenv.load_dotenv = lambda *_a, **_kw: False
os.environ.update({
    'DATABASE_URL': '', 'LESSA_DB_PATH': str(root / 'fixture.sqlite3'),
    'DEMO_MODE': 'true', 'GEMINI_API_KEY': '', 'LIVEAVATAR_API_KEY': '',
    'LESSA_TEACHER_STUDIO': 'false', 'LESSA_TEACHER_PASSWORD': '',
    'LESSA_MANAGED_AUTH': str(managed).lower(), 'LESSA_IDENTITY_FIXTURE': str(managed).lower(),
    'LESSA_DEMO_PASSWORD': 'local-synthetic-only',
    'LESSA_ALLOWED_ORIGINS': origin, 'LESSA_AUTH_ORIGIN': origin,
    'LESSA_ALLOW_LEGACY_WS': 'false', 'LESSA_GOOGLE_AUTH': 'false',
    'SUPABASE_URL': 'http://127.0.0.1:54321',
    'SUPABASE_PUBLISHABLE_KEY': 'local-fixture', 'SUPABASE_JWKS_URL': '',
    'LESSA_SESSION_ENCRYPTION_KEY': key.read_text(),
})
from app import main
from app.workspace import LessonRun
from front_door import FrontDoor
from identity_fixture import FixtureProvider, install

provider = FixtureProvider()
state_file = root / 'provider.json'
if state_file.exists():
    state = json.loads(state_file.read_text())
    state['secret'] = base64.b64decode(state['secret'])
    state['expired_mail'] = set(state['expired_mail'])
    state['mail'] = {k: tuple(v) for k, v in state['mail'].items()}
    provider.__dict__.update(state)
if managed:
    install(main.app, provider)


def persist_provider():
    state = {**provider.__dict__, 'secret': base64.b64encode(provider.secret).decode(),
             'expired_mail': list(provider.expired_mail)}
    pending = state_file.with_suffix('.tmp')
    pending.write_text(json.dumps(state))
    pending.replace(state_file)


def armed(point):
    control = root / 'pause'
    return control.exists() and control.read_text() == point


def barrier(point):
    if armed(point):
        (root / 'reached').write_text(point)
        while armed(point):
            time.sleep(.01)


save_board = LessonRun.save_board
def save_at_boundary(self, payloads):
    barrier('before_commit')
    save_board(self, payloads)
    barrier('after_commit')
LessonRun.save_board = save_at_boundary

send_safe = main.send_safe
async def send_at_boundary(ws, lock, payload):
    if payload['type'] == 'turn_complete' and armed('before_completion'):
        (root / 'reached').write_text('before_completion')
        while armed('before_completion'):
            await asyncio.sleep(.01)
    await send_safe(ws, lock, payload)
main.send_safe = send_at_boundary

front = FrontDoor(main.app)
async def application(scope, receive, send):
    async def persisted_send(message):
        if message['type'] == 'http.response.start':
            persist_provider()
        await send(message)
    await front(scope, receive, persisted_send)

uvicorn.run(application, host='127.0.0.1', port=port, access_log=False,
            ws_max_size=1048576, ws_max_queue=16)
