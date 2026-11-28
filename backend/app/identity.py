"""Same-origin identity, sessions, profile and account lifecycle."""
import json
import logging
import os
import re
import secrets
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Literal
from urllib.parse import urlsplit
from uuid import uuid4

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from .identity_provider import ProviderError, Supabase
from .workspace import ACTIVE_RUNS, db, digest, postgres_url, profile

router = APIRouter(prefix='/api/auth')
COOKIE = 'lessa_session'
FLOW = 'lessa_oauth'
POLICY = 'adult-pilot-v1'
SESSION_SECONDS = 8 * 60 * 60
RECOVERY_SECONDS = 10 * 60
SUBJECTS = ('math', 'physics', 'chemistry', 'programming')
_limiter = defaultdict(deque)
_limiter_lock = Lock()
LIMITS = {'mail': 12, 'mail_account': 3, 'login': 20, 'login_account': 8,
          'verify': 20, 'reset': 8, 'google': 12, 'callback': 20,
          'delete': 6, 'delete_account': 3, 'refresh': 4, 'lesson_socket': 60}


def managed():
    return os.getenv('LESSA_MANAGED_AUTH') == 'true'


def origin():
    return os.environ['LESSA_AUTH_ORIGIN']


def secure_cookie():
    return urlsplit(origin()).scheme == 'https'


def validate_configuration():
    if not managed():
        return
    url = urlsplit(origin())
    if (not url.hostname or url.path or url.username or url.password or url.query or url.fragment
            or (url.scheme != 'https' and not
                (url.scheme == 'http' and url.hostname in ('localhost', '127.0.0.1', '::1')))):
        raise RuntimeError('Configure exactly one HTTPS app origin or a loopback test origin.')
    if os.getenv('LESSA_DB_PATH') and url.hostname not in ('localhost', '127.0.0.1', '::1'):
        raise RuntimeError('Managed auth requires PostgreSQL outside loopback.')
    if not os.getenv('LESSA_DB_PATH') and not postgres_url():
        raise RuntimeError('Configure DATABASE_URL or explicitly select loopback SQLite.')
    Supabase()
    cipher()
    for action in LIMITS:
        rate_limit(action)


def cipher():
    return Fernet(os.environ['LESSA_SESSION_ENCRYPTION_KEY'].encode())


def now():
    return int(time.time())


def provider():
    return Supabase()


def auth_response(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Referrer-Policy'] = 'no-referrer'
    return response


def require_managed():
    if not managed():
        raise HTTPException(404, 'Personal accounts are unavailable in this environment.')


def check_origin(request):
    if request.headers.get('origin') != origin():
        raise HTTPException(403, 'This request must come from the Lessa site.')


def browser_write(request: Request):
    require_managed()
    check_origin(request)


def rate_limit(action):
    setting = 'LESSA_AUTH_' + action.upper() + '_PER_MINUTE'
    try:
        limit = int(os.getenv(setting, str(LIMITS[action])))
        if 1 <= limit <= 1000:
            return limit
    except ValueError:
        pass
    raise RuntimeError(f'{setting} must be an integer from 1 to 1000.')


def consume(action, identifier):
    key = (action, identifier)
    timestamp = time.monotonic()
    cutoff = timestamp - 60
    limit = rate_limit(action)
    with _limiter_lock:
        if len(_limiter) >= 4096:
            for entry in list(_limiter):
                if _limiter[entry][-1] <= cutoff:
                    del _limiter[entry]
            if key not in _limiter and len(_limiter) >= 4096:
                raise HTTPException(429, 'Try again in a minute.', headers={'Retry-After': '60'})
        entries = _limiter[key]
        while entries and entries[0] <= cutoff:
            entries.popleft()
        if len(entries) >= limit:
            raise HTTPException(429, 'Try again in a minute.', headers={'Retry-After': '60'})
        entries.append(timestamp)


def admission(request, action, account=None):
    consume(action, request.client.host if request.client else 'unknown')
    if account is not None:
        consume(action + '_account', digest(account))


def provider_call(action, message):
    try:
        return action()
    except ProviderError as error:
        if error.status == 429:
            raise HTTPException(429, 'Try again in a minute.') from None
        if error.status >= 500:
            raise HTTPException(503, 'Account service temporarily unavailable.') from None
        raise HTTPException(401, message) from None


def cookie(response, name, value, ttl):
    response.set_cookie(name, value, max_age=ttl, secure=secure_cookie(), httponly=True,
                        samesite='lax', path='/')
    return response


def clear(response, name=COOKIE):
    response.delete_cookie(name, secure=secure_cookie(), httponly=True, samesite='lax', path='/')
    return response


class Email(BaseModel):
    model_config = ConfigDict(extra='forbid')
    email: str = Field(min_length=3, max_length=254)

    @field_validator('email')
    @classmethod
    def email_format(cls, value):
        value = value.strip().casefold()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
            raise ValueError('Enter a valid email.')
        return value


class Login(Email):
    password: SecretStr = Field(min_length=1, max_length=128)


class Signup(Login):
    adult: Literal[True]


class Verification(BaseModel):
    model_config = ConfigDict(extra='forbid')
    token_hash: SecretStr = Field(min_length=16, max_length=256)
    purpose: Literal['email', 'recovery']


class NewPassword(BaseModel):
    model_config = ConfigDict(extra='forbid')
    password: SecretStr = Field(min_length=10, max_length=128)


class Preferences(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(default='', max_length=80)
    academic_level: Literal['', 'Class 10', 'Secondary', 'Higher education', 'Independent learner'] = ''
    curriculum: Literal['class10-math'] | None = None
    subjects: list[Literal['math', 'physics', 'chemistry', 'programming']] = Field(default_factory=list, max_length=4)
    language: Literal['en', 'hi', 'hinglish'] = 'en'
    mode: Literal['chat', 'voice', 'video'] = 'chat'
    goal: str = Field(default='', max_length=400)
    step: int = Field(default=1, ge=1, le=5)
    complete: bool = False
    adult: bool = False


def locate(connection, issuer, subject):
    return connection.execute(
        'SELECT student_id,status,role FROM external_identities WHERE issuer=? AND subject=?',
        (issuer, subject)).fetchone()


def start_session(service, tokens, *, purpose='app', previous=None, step_up_id=None):
    subject, email, provider_expires = provider_call(
        lambda: service.identity(tokens), 'Verify your email or sign in again.')
    ts = now()
    ttl = RECOVERY_SECONDS if purpose == 'recovery' else SESSION_SECONDS
    raw = secrets.token_urlsafe(32)
    with db() as connection:
        connection.execute('BEGIN IMMEDIATE')
        identity = locate(connection, service.issuer, subject)
        if step_up_id and (identity is None or identity['student_id'] != step_up_id):
            raise HTTPException(401, 'Confirm the same Google account.')
        if identity is None:
            if purpose != 'app':
                raise HTTPException(401, 'Sign in to create your Lessa account first.')
            uid = str(uuid4())
            connection.execute('INSERT INTO students (id,name,handle,salt,passcode_hash) VALUES (?,?,?,?,?)',
                               (uid, 'Learner', uid, secrets.token_hex(16), secrets.token_hex(32)))
            # Learner ownership uses the internal ID, never email. A legacy
            # UNIQUE email slot is kept synthetic and never exposed to clients.
            connection.execute('INSERT INTO student_profiles VALUES (?,?,?,?,?)', (uid, uid + '@identity.invalid', 'L', '', ''))
            connection.execute('INSERT INTO external_identities VALUES (?,?,?,?,?,?,?)',
                               (service.issuer, subject, uid, 'active', 'student', ts, ts))
            connection.execute("INSERT INTO learning_preferences VALUES (?,'en','chat',NULL,1,0,NULL,NULL,?)", (uid, ts))
        elif identity['status'] != 'active':
            raise HTTPException(401, 'This Lessa account is unavailable.')
        else:
            uid = identity['student_id']
        connection.execute('DELETE FROM identity_sessions WHERE expires_at<=?', (ts,))
        if previous:
            connection.execute('DELETE FROM identity_sessions WHERE digest=?', (digest(previous),))
        private = {k: tokens[k] for k in ('access_token', 'refresh_token')}
        private['email'] = email
        encrypted = cipher().encrypt(json.dumps(private).encode()).decode()
        connection.execute("""
          INSERT INTO identity_sessions (digest,student_id,credentials,provider_expires,expires_at,
                                         authenticated_at,google_reauthenticated,purpose)
          VALUES (?,?,?,?,?,?,?,?)
        """, (digest(raw), uid, encrypted, provider_expires, ts + ttl, ts, ts if step_up_id else None, purpose))
    return raw, ttl


def load_session(connection, raw, purpose):
    return connection.execute("""
      SELECT s.*, i.issuer, i.subject, i.role, p.complete
      FROM identity_sessions s JOIN external_identities i ON i.student_id=s.student_id
      JOIN learning_preferences p ON p.student_id=s.student_id
      WHERE s.digest=? AND s.purpose=? AND s.expires_at>? AND i.status='active'
    """, (digest(raw), purpose, now())).fetchone()


def session(raw, *, purpose='app', refresh=False, private=False):
    if not managed() or not raw or not re.fullmatch(r'[A-Za-z0-9_-]{43}', raw):
        return None
    with db() as connection:
        row = load_session(connection, raw, purpose)
        if row is None:
            return None
        if row['provider_expires'] <= now() + 30 and refresh:
            connection.execute('BEGIN IMMEDIATE')
            row = load_session(connection, raw, purpose)
            if row is None:
                return None
            if row['provider_expires'] <= now() + 30:
                consume('refresh', digest(raw))
                service = provider()
                try:
                    previous = json.loads(cipher().decrypt(row['credentials'].encode()))
                    tokens = service.refresh(previous['refresh_token'])
                    subject, email, expiry = service.identity(tokens)
                    if (service.issuer, subject) != (row['issuer'], row['subject']):
                        raise ProviderError(401)
                except (InvalidToken, ProviderError) as error:
                    if isinstance(error, ProviderError) and (error.status >= 500 or error.status == 429):
                        raise HTTPException(503, 'Account service temporarily unavailable.') from None
                    connection.execute('DELETE FROM identity_sessions WHERE digest=?', (digest(raw),))
                    return None
                tokens = {k: tokens[k] for k in ('access_token', 'refresh_token')}
                tokens['email'] = email
                encrypted = cipher().encrypt(json.dumps(tokens).encode()).decode()
                connection.execute('UPDATE identity_sessions SET credentials=?,provider_expires=? WHERE digest=?',
                                   (encrypted, expiry, digest(raw)))
                row = load_session(connection, raw, purpose)
        if row['provider_expires'] <= now():
            return None
        result = {'id': row['student_id'], 'role': row['role'], 'managed': True,
                  'complete': bool(row['complete']), 'authenticated_at': row['authenticated_at'],
                  'google_reauthenticated': row['google_reauthenticated']}
        if private:
            try:
                result.update(json.loads(cipher().decrypt(row['credentials'].encode())))
            except InvalidToken:
                return None
        return result


def require_session(request, *, private=False, purpose='app'):
    result = session(request.cookies.get(COOKIE), refresh=True, private=private, purpose=purpose)
    if not result:
        raise HTTPException(401, 'Sign in to continue.')
    return result


def managed_account(request: Request):
    require_managed()
    return require_session(request, private=True)


def account_document(connection, actor):
    uid = actor['id']
    data = profile(connection, uid)
    prefs = dict(connection.execute('SELECT * FROM learning_preferences WHERE student_id=?', (uid,)).fetchone())
    prefs.pop('student_id')
    prefs['complete'] = bool(prefs['complete'])
    data.update(email=actor['email'], role=actor['role'], managed=True, preferences=prefs)
    return data


@router.get('/configuration')
def configuration(response: Response):
    auth_response(response)
    return {'managed': managed(), 'google': managed() and os.getenv('LESSA_GOOGLE_AUTH') == 'true',
            'fixture': managed() and os.getenv('LESSA_IDENTITY_FIXTURE') == 'true'}


@router.post('/signup', status_code=202, dependencies=[Depends(browser_write)])
def signup(body: Signup, request: Request, response: Response):
    admission(request, 'mail', body.email)
    password = body.password.get_secret_value()
    if len(password) < 10:
        raise HTTPException(422, 'Choose at least 10 characters.')
    request_email(lambda: provider().signup(body.email, password))
    auth_response(response)
    return {'message': 'If this address can register, check your email to verify it.'}


def request_email(send):
    try:
        send()
    except ProviderError as error:
        # Provider responses can vary with account existence or cooldown.
        # Return the same acknowledgement for every syntactically valid request.
        if error.status >= 500:
            logging.getLogger('lessa').warning('Authentication mail request failed at provider (HTTP %s)', error.status)


@router.post('/login', dependencies=[Depends(browser_write)])
def login(body: Login, request: Request, response: Response):
    admission(request, 'login', body.email)
    service = provider()
    tokens = provider_call(lambda: service.password(body.email, body.password.get_secret_value()),
                           'Email or password is incorrect, or email verification is incomplete.')
    raw, ttl = start_session(service, tokens, previous=request.cookies.get(COOKIE))
    cookie(auth_response(response), COOKIE, raw, ttl)
    return {'next': '/app/'}


@router.post('/recover', status_code=202, dependencies=[Depends(browser_write)])
def recover(body: Email, request: Request, response: Response):
    admission(request, 'mail', body.email)
    request_email(lambda: provider().recover(body.email))
    auth_response(response)
    return {'message': 'If that address is eligible, we sent a password reset link.'}


@router.post('/resend', status_code=202, dependencies=[Depends(browser_write)])
def resend(body: Email, request: Request, response: Response):
    admission(request, 'mail', body.email)
    request_email(lambda: provider().resend(body.email))
    auth_response(response)
    return {'message': 'If confirmation is still needed, check your email for a new link.'}


@router.post('/verify', dependencies=[Depends(browser_write)])
def verify(body: Verification, request: Request, response: Response):
    admission(request, 'verify')
    service = provider()
    tokens = provider_call(lambda: service.verify_email(body.token_hash.get_secret_value(), body.purpose),
                           'The email link is invalid or expired.')
    purpose = 'recovery' if body.purpose == 'recovery' else 'app'
    raw, ttl = start_session(service, tokens, purpose=purpose, previous=request.cookies.get(COOKIE))
    cookie(auth_response(response), COOKIE, raw, ttl)
    return {'next': '/reset/' if purpose == 'recovery' else '/onboarding/'}


@router.post('/reset', dependencies=[Depends(browser_write)])
def reset(body: NewPassword, request: Request, response: Response):
    admission(request, 'reset')
    actor = require_session(request, private=True, purpose='recovery')
    with db() as connection:
        connection.execute('DELETE FROM identity_sessions WHERE student_id=?', (actor['id'],))
    provider_call(lambda: provider().reset(actor['access_token'], body.password.get_secret_value()),
                  'The recovery session expired. Request another link.')
    clear(auth_response(response))
    return {'next': '/login/'}


@router.post('/google', dependencies=[Depends(browser_write)])
def google(request: Request, response: Response, purpose: Literal['login', 'delete'] = 'login'):
    if os.getenv('LESSA_GOOGLE_AUTH') != 'true':
        raise HTTPException(404, 'Google sign-in is not configured.')
    admission(request, 'google')
    verifier = secrets.token_urlsafe(48)
    state = secrets.token_urlsafe(24)
    flow = state + '.' + verifier
    if purpose == 'delete':
        require_session(request)
        flow += '.' + digest(request.cookies[COOKIE])
    cookie(auth_response(response), FLOW, flow, 300)
    return {'next': provider().google_url(origin() + '/api/auth/callback/' + state, verifier)}


@router.get('/callback/{state}')
def callback(request: Request, state: str, code: str = ''):
    require_managed()
    admission(request, 'callback')
    flow = request.cookies.get(FLOW, '')
    expected, _, remainder = flow.partition('.')
    verifier, _, session_digest = remainder.partition('.')
    target = '/login/?status=callback-failed'
    raw = None
    matched_state = bool(re.fullmatch(r'[A-Za-z0-9_-]{32}', state)
                         and secrets.compare_digest(expected, state))
    if matched_state and code and len(code) <= 256 and re.fullmatch(r'[A-Za-z0-9_-]{64}', verifier):
        service = provider()
        try:
            step_up_id = None
            if session_digest:
                current = request.cookies.get(COOKIE, '')
                if not secrets.compare_digest(digest(current), session_digest):
                    raise HTTPException(401, 'Sign in to continue.')
                step_up_id = require_session(request)['id']
            tokens = provider_call(lambda: service.exchange(code, verifier), 'Sign-in could not be completed.')
            raw, ttl = start_session(service, tokens, previous=request.cookies.get(COOKIE), step_up_id=step_up_id)
            target = '/settings/' if step_up_id else '/app/'
        except HTTPException:
            pass
    response = auth_response(RedirectResponse(target, status_code=303))
    if matched_state:
        clear(response, FLOW)
    if raw:
        cookie(response, COOKIE, raw, ttl)
    return response


@router.post('/logout', status_code=204, dependencies=[Depends(browser_write)])
def logout(request: Request):
    raw = request.cookies.get(COOKIE)
    actor = session(raw, private=True)
    if raw:
        with db() as connection:
            connection.execute('DELETE FROM identity_sessions WHERE digest=?', (digest(raw),))
    if actor:
        try:
            provider().revoke(actor['access_token'])
        except ProviderError:
            pass  # Local revocation is authoritative even during provider outage.
    return clear(auth_response(Response(status_code=204)))


@router.get('/profile')
def get_profile(response: Response, actor=Depends(managed_account)):
    auth_response(response)
    with db() as connection:
        return account_document(connection, actor)


@router.put('/profile', dependencies=[Depends(browser_write)])
def put_profile(body: Preferences, response: Response, actor=Depends(managed_account)):
    uid = actor['id']
    if body.curriculum and (body.academic_level != 'Class 10' or 'math' not in body.subjects):
        raise HTTPException(422, 'Class 10 Mathematics requires Class 10 and Mathematics.')
    with db() as connection:
        connection.execute('BEGIN IMMEDIATE')
        before = connection.execute('SELECT * FROM learning_preferences WHERE student_id=?', (uid,)).fetchone()
        if before is None:
            raise HTTPException(401, 'Sign in to continue.')
        consent = before['consent_at'] or (now() if body.adult else None)
        complete = bool(before['complete'] or body.complete)
        if complete and (not consent or not body.name or not body.academic_level or not body.subjects):
            raise HTTPException(422, 'Enter your name, academic level, subjects and adult-pilot confirmation.')
        connection.execute('UPDATE students SET name=? WHERE id=?', (body.name or 'Learner', uid))
        initials = ''.join(part[0].upper() for part in body.name.split()[:2]) or 'L'
        connection.execute('UPDATE student_profiles SET initials=?,academic_level=?,goal=? WHERE student_id=?',
                           (initials, body.academic_level, body.goal, uid))
        connection.execute('DELETE FROM enrollments WHERE student_id=?', (uid,))
        connection.executemany('INSERT OR IGNORE INTO enrollments VALUES (?,?)',
                               [(uid, subject) for subject in body.subjects])
        connection.execute("""
          UPDATE learning_preferences SET language=?,mode=?,curriculum=?,step=?,complete=?,policy_version=?,
          consent_at=?,updated_at=? WHERE student_id=?
        """, (body.language, body.mode, body.curriculum, body.step, int(complete), POLICY if consent else None,
              consent, now(), uid))
        auth_response(response)
        return account_document(connection, actor)


class DeleteAccount(Email):
    password: SecretStr | None = Field(default=None, max_length=128)
    confirmation: Literal['DELETE']


def revoke_account(uid, status):
    with db() as connection:
        connection.execute('BEGIN IMMEDIATE')
        connection.execute("UPDATE external_identities SET status=?,updated_at=? WHERE student_id=? AND status='active'",
                           (status, now(), uid))
        connection.execute('DELETE FROM identity_sessions WHERE student_id=?', (uid,))


@router.post('/delete', status_code=202, dependencies=[Depends(browser_write)])
def request_deletion(body: DeleteAccount, request: Request, actor=Depends(managed_account)):
    admission(request, 'delete', actor['id'])
    service = provider()
    if body.email != actor['email']:
        raise HTTPException(401, 'Confirm your current account credentials.')
    if body.password:
        tokens = provider_call(lambda: service.password(body.email, body.password.get_secret_value()),
                               'Confirm your current account credentials.')
        subject, _, _ = provider_call(lambda: service.identity(tokens), 'Confirm your current account credentials.')
        with db() as connection:
            mapped = locate(connection, service.issuer, subject)
        if not mapped or mapped['student_id'] != actor['id']:
            raise HTTPException(401, 'Confirm your current account credentials.')
    elif (actor['google_reauthenticated'] or 0) <= now() - 300:
        raise HTTPException(401, 'Confirm your password or reauthenticate with Google.')
    revoke_account(actor['id'], 'deleting')
    try:
        purge_account(actor['id'], service)
    except ProviderError:
        pass  # The durable deleting row is the retry queue.
    return clear(auth_response(Response(status_code=202)))


def purge_account(uid, service):
    with db() as connection:
        row = connection.execute("SELECT issuer,subject FROM external_identities WHERE student_id=? AND status='deleting'",
                                 (uid,)).fetchone()
        owned = [thread['id'] for thread in connection.execute('SELECT id FROM threads WHERE student_id=?', (uid,))]
    if not row or any(thread in ACTIVE_RUNS for thread in owned):
        return
    if row['issuer'] != service.issuer:
        raise ProviderError(503)
    service.delete(row['subject'])
    with db() as connection:
        connection.execute('BEGIN IMMEDIATE')
        # All statements are scoped to the disabled principal and ordered by FK.
        for query in (
            'DELETE FROM check_attempts WHERE run_id IN (SELECT r.id FROM lesson_runs r JOIN threads t ON t.id=r.thread_id WHERE t.student_id=?)',
            'DELETE FROM messages WHERE thread_id IN (SELECT id FROM threads WHERE student_id=?)',
            'DELETE FROM board_events WHERE thread_id IN (SELECT id FROM threads WHERE student_id=?)',
            'DELETE FROM lesson_runs WHERE thread_id IN (SELECT id FROM threads WHERE student_id=?)',
            'DELETE FROM targeted_questions WHERE assessment_id IN (SELECT id FROM assessment_sessions WHERE student_id=?)',
            'DELETE FROM review_history WHERE attempt_id IN (SELECT id FROM learner_attempts WHERE student_id=?)',
            'UPDATE learner_attempts SET resolved_by=NULL WHERE student_id=?',
        ):
            connection.execute(query, (uid,))
        for table in ('threads', 'assessment_sessions', 'learner_attempts', 'concept_mastery', 'review_schedule',
                      'identity_sessions', 'credentials', 'learning_preferences', 'enrollments', 'student_profiles'):
            connection.execute(f'DELETE FROM {table} WHERE student_id=?', (uid,))
        connection.execute("UPDATE external_identities SET student_id=NULL,status='deleted',updated_at=? WHERE student_id=?",
                           (now(), uid))
        connection.execute('DELETE FROM students WHERE id=?', (uid,))


def retry_deletions():
    require_managed()
    service = provider()
    with db() as connection:
        pending = [row['student_id'] for row in connection.execute(
            "SELECT student_id FROM external_identities WHERE status='deleting'")]
    for uid in pending:
        purge_account(uid, service)
