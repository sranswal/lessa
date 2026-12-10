"""Persistent demo workspace. Credentials are opaque and revocable."""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr
from . import curriculum, learner
from .identity_schema import migrate as migrate_identity
from .question_generation import generate_or_fallback
from .runtime_policy import scripted_teaching
from .subject_teachers import TEACHERS, scope_topic, subject_teacher

router = APIRouter(prefix='/api')
ACTIVE_RUNS: dict[str, str] = {}
DEFAULT_DB = Path(__file__).resolve().parents[1] / 'data' / 'lessa.sqlite3'
DEMO_ID = 'lessa-demo-student'
DEMO_EMAIL = 'ananya.sharma@lessa.demo'
TEACHER_ID = 'lessa-demo-teacher'
TEACHER_EMAIL = 'teacher@lessa.demo'

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, handle TEXT NOT NULL UNIQUE,
  salt TEXT NOT NULL, passcode_hash TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS credentials (
  digest TEXT PRIMARY KEY, student_id TEXT NOT NULL REFERENCES students(id),
  expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS subjects (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS teacher_profiles (
    subject_id TEXT PRIMARY KEY REFERENCES subjects(id),
    profile TEXT NOT NULL,
    revision INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS student_profiles (
  student_id TEXT PRIMARY KEY REFERENCES students(id), email TEXT NOT NULL UNIQUE,
  initials TEXT NOT NULL, academic_level TEXT NOT NULL, goal TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS enrollments (
  student_id TEXT NOT NULL REFERENCES students(id), subject_id TEXT NOT NULL REFERENCES subjects(id),
  PRIMARY KEY(student_id, subject_id)
);
CREATE TABLE IF NOT EXISTS topics (
  id TEXT PRIMARY KEY, subject_id TEXT NOT NULL REFERENCES subjects(id), name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS threads (
  id TEXT PRIMARY KEY, student_id TEXT NOT NULL REFERENCES students(id),
  topic_id TEXT NOT NULL REFERENCES topics(id),
  last_topic TEXT NOT NULL, level TEXT NOT NULL DEFAULT 'beginner',
  context TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS student_threads ON threads(student_id, updated_at);
CREATE TABLE IF NOT EXISTS lesson_runs (
  id TEXT PRIMARY KEY, thread_id TEXT NOT NULL REFERENCES threads(id), mode TEXT NOT NULL,
  started_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  ended_at TEXT, summary TEXT
);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES lesson_runs(id),
  thread_id TEXT NOT NULL REFERENCES threads(id),
  role TEXT NOT NULL CHECK (role IN ('student','tutor')), text TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS thread_messages ON messages(thread_id, id);
CREATE TABLE IF NOT EXISTS board_events (
  thread_id TEXT NOT NULL REFERENCES threads(id), revision INTEGER NOT NULL,
  payload TEXT NOT NULL, PRIMARY KEY(thread_id, revision)
);
CREATE TABLE IF NOT EXISTS check_attempts (
  run_id TEXT NOT NULL REFERENCES lesson_runs(id), ordinal INTEGER NOT NULL,
  question TEXT NOT NULL, answer TEXT NOT NULL, outcome TEXT NOT NULL,
  PRIMARY KEY(run_id, ordinal)
);
INSERT OR IGNORE INTO subjects VALUES ('math','Mathematics'), ('physics','Physics');
INSERT OR IGNORE INTO topics VALUES
  ('pythagoras','math','Pythagorean theorem'), ('linear','math','Linear functions'),
  ('forces','physics','Forces on a box');
"""

NOW = "strftime('%Y-%m-%dT%H:%M:%fZ','now')"
THREADS = """
SELECT t.id, CASE WHEN t.topic_id LIKE 'open-%' THEN NULL ELSE t.topic_id END AS topic_id,
       t.last_topic, t.level, t.created_at, t.updated_at,
       t.chapter_id, t.concept_id, COALESCE(t.title, c.name) AS title, t.archived_at,
       ch.title AS chapter, co.title AS concept,
       c.name AS topic, c.subject_id, s.name AS subject,
       (SELECT substr(m.text,1,160) FROM messages m
        WHERE m.thread_id=t.id ORDER BY m.id DESC LIMIT 1) AS preview
FROM threads t JOIN topics c ON c.id=t.topic_id JOIN subjects s ON s.id=c.subject_id
LEFT JOIN chapters ch ON ch.id=t.chapter_id LEFT JOIN concepts co ON co.id=t.concept_id
"""


def database_path():
    return Path(os.getenv('LESSA_DB_PATH', str(DEFAULT_DB)))


def postgres_url():
    return None if os.getenv('LESSA_DB_PATH') else os.getenv('DATABASE_URL') or None


def open_db():
    if url := postgres_url():
        from .postgres import Postgres
        return Postgres(url, pooled=True)
    conn = sqlite3.connect(database_path(), timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


@contextmanager
def db():
    conn = open_db()
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def initialize(*, seed_accounts=True):
    postgres = bool(postgres_url())
    runtime_role = os.getenv('LESSA_POSTGRES_RUNTIME_ROLE')
    if runtime_role and (not postgres or os.getenv('LESSA_POSTGRES_MIGRATE') != 'false'):
        raise RuntimeError('A restricted PostgreSQL runtime requires migrations to be explicitly disabled.')
    if postgres and os.getenv('LESSA_POSTGRES_MIGRATE', 'true') == 'false':
        with db() as conn:
            if runtime_role:
                conn.check_runtime_role(runtime_role)
            conn.check_private_schema(managed=os.getenv('LESSA_MANAGED_AUTH') == 'true')
        return
    if not postgres:
        database_path().parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        if postgres:
            conn.lock_writes()
            conn.create_schema()
        else:
            conn.execute('PRAGMA journal_mode=WAL')
        conn.executescript(SCHEMA)
        learner.initialize_graph(conn)
        curriculum.initialize(conn)
        if os.getenv('LESSA_MANAGED_AUTH') == 'true':
            migrate_identity(conn)
            seed_accounts = False
        for teacher in TEACHERS.values():
            conn.execute('INSERT OR IGNORE INTO subjects VALUES (?,?)', (teacher.subject_id, teacher.subject))
            conn.execute('INSERT OR IGNORE INTO topics VALUES (?,?,?)',
                         (scope_topic(teacher.subject_id), teacher.subject_id, teacher.subject))
        if postgres:
            from .postgres import ORDERED_TABLES
            for table in ORDERED_TABLES:
                conn.execute(f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS rowid BIGINT GENERATED BY DEFAULT AS IDENTITY')
            conn.secure_private_schema()
        if not seed_accounts:
            return
        learner.import_existing_checks(conn)
        teacher_password = os.getenv('LESSA_TEACHER_PASSWORD')
        if teacher_password and len(teacher_password) < 8:
            raise RuntimeError('LESSA_TEACHER_PASSWORD must have at least eight characters.')
        if teacher_password and not conn.execute('SELECT 1 FROM students WHERE id=?', (TEACHER_ID,)).fetchone():
            salt = secrets.token_hex(16)
            conn.execute('INSERT INTO students(id,name,handle,salt,passcode_hash) VALUES (?,?,?,?,?)',
                         (TEACHER_ID, 'Demo Teacher', TEACHER_EMAIL, salt, passcode_hash(teacher_password, salt)))
            conn.execute('INSERT INTO student_profiles VALUES (?,?,?,?,?)',
                         (TEACHER_ID, TEACHER_EMAIL, 'DT', 'Class 10 Teacher', 'Review class learning progress'))
        password = os.getenv('LESSA_DEMO_PASSWORD')
        if password and len(password) < 8:
            raise RuntimeError('LESSA_DEMO_PASSWORD must have at least eight characters.')
        student = conn.execute('SELECT salt, passcode_hash FROM students WHERE id=?', (DEMO_ID,)).fetchone()
        if student is None and password:
            salt = secrets.token_hex(16)
            conn.execute('INSERT INTO students(id,name,handle,salt,passcode_hash) VALUES (?,?,?,?,?)',
                         (DEMO_ID, 'Ananya Sharma', DEMO_EMAIL, salt, passcode_hash(password, salt)))
            conn.execute('INSERT INTO student_profiles VALUES (?,?,?,?,?)',
                         (DEMO_ID, DEMO_EMAIL, 'AS', 'Class 10',
                          'Prepare for board exams in Mathematics and Physics'))
            conn.executemany('INSERT INTO enrollments VALUES (?,?)',
                             [(DEMO_ID, 'math'), (DEMO_ID, 'physics')])
        elif not postgres and student and password and not hmac.compare_digest(
            student['passcode_hash'], passcode_hash(password, student['salt']),
        ):
            salt = secrets.token_hex(16)
            conn.execute('UPDATE students SET salt=?,passcode_hash=? WHERE id=?',
                         (salt, passcode_hash(password, salt), DEMO_ID))
            conn.execute('DELETE FROM credentials WHERE student_id=?', (DEMO_ID,))
        if student or password:
            conn.executemany('INSERT OR IGNORE INTO enrollments VALUES (?,?)',
                             [(DEMO_ID, subject_id) for subject_id in TEACHERS])


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def passcode_hash(passcode, salt):
    return hashlib.scrypt(passcode.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def account_for_token(token):
    if not token or not re.fullmatch(r'[A-Za-z0-9_-]{43}', token):
        return None
    with db() as conn:
        row = conn.execute(f"""
            SELECT s.id, s.name FROM students s JOIN credentials c ON c.student_id=s.id
            WHERE c.digest=? AND s.id IN (?,?) AND c.expires_at>{NOW}
        """, (digest(token), DEMO_ID, TEACHER_ID)).fetchone()
        return dict(row) if row else None


def student_for_token(token):
    account = account_for_token(token)
    return account if account and account['id'] == DEMO_ID else None


def account_or_error(token):
    account = account_for_token(token)
    if account is None:
        raise HTTPException(401, 'Your demo session has expired. Sign in again.')
    return account


def bearer(authorization: str | None = Header(default=None)):
    scheme, _, token = (authorization or '').partition(' ')
    if scheme.lower() != 'bearer':
        raise HTTPException(401, 'Sign in to continue.')
    return token


def current_account(request: Request):
    from .identity import check_origin, managed, require_session
    if managed():
        if request.method not in ('GET', 'HEAD', 'OPTIONS'):
            check_origin(request)
        return require_session(request, private=request.url.path == '/api/me')
    return account_or_error(bearer(request.headers.get('authorization')))


def current_student(student=Depends(current_account)):
    if student.get('managed'):
        if student['role'] != 'student' or not student['complete']:
            raise HTTPException(403, 'Complete student onboarding to continue.')
    elif student['id'] != DEMO_ID:
        raise HTTPException(401, 'Your demo session has expired. Sign in again.')
    return student


class SignIn(BaseModel):
    email: str
    password: SecretStr


class NewThread(BaseModel):
    subject_id: str | None = Field(default=None, min_length=1, max_length=60)
    topic_id: str | None = Field(default=None, min_length=1, max_length=60)
    chapter_id: str | None = None
    concept_id: str | None = None
    title: str | None = Field(default=None, min_length=1, max_length=100)


class ThreadUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    archived: bool | None = None


class AssessmentRequest(BaseModel):
    kind: str
    concept_id: str | None = None
    chapter_id: str | None = None


class TargetedRequest(BaseModel):
    concept_id: str


class AssessmentAnswer(BaseModel):
    id: str
    answer: str = Field(min_length=1, max_length=300)
    reasoning: str = Field(default='', max_length=600)


class AssessmentSubmission(BaseModel):
    answers: list[AssessmentAnswer] = Field(max_length=14)


def assessment_for(conn, student, assessment_id):
    row = conn.execute('SELECT * FROM assessment_sessions WHERE id=? AND student_id=?',
                       (assessment_id, student)).fetchone()
    if row is None:
        raise HTTPException(404, 'Assessment not found.')
    return row


def assessment_questions(conn, row):
    target = conn.execute('SELECT * FROM targeted_questions WHERE assessment_id=?', (row['id'],)).fetchone()
    if target:
        return [json.loads(target['question'])], {
            'title': target['concept_title'], 'reason': target['reason'],
        }
    return [learner.BANK[key] for key in json.loads(row['question_ids'])], None


def assessment_document(conn, row):
    questions, target = assessment_questions(conn, row)
    return {'id':row['id'],'kind':row['purpose'] or row['kind'],'state':row['state'],
            'questions':[learner.public_question(question) for question in questions],
            **({'target': target} if target else {})}


@router.get('/learner')
def learner_progress(student=Depends(current_student)):
    with db() as conn:
        concepts = learner.graph(conn, student['id'])
        evidence = [dict(row) for row in conn.execute("""
            SELECT id,concept_id,kind,prompt,difficulty,answer,reasoning,outcome,quality,category,explanation,created_at,resolved_by
            FROM learner_attempts WHERE student_id=? ORDER BY id DESC LIMIT 100
        """, (student['id'],))]
        diagnostic = conn.execute("""
            SELECT state FROM assessment_sessions WHERE student_id=? AND kind='diagnostic'
            ORDER BY rowid DESC LIMIT 1
        """, (student['id'],)).fetchone()
        completed_assessments = [dict(row) for row in conn.execute("""
            SELECT COALESCE(purpose, kind) AS kind, COUNT(*) AS count
            FROM assessment_sessions WHERE student_id=? AND state='completed'
            GROUP BY COALESCE(purpose, kind) ORDER BY kind
        """, (student['id'],))]
        review_history = [dict(row) for row in conn.execute("""
            SELECT h.attempt_id,a.concept_id,a.kind,a.created_at,h.due_on,h.interval_days,h.outcome
            FROM review_history h JOIN learner_attempts a ON a.id=h.attempt_id
            WHERE a.student_id=? ORDER BY a.id DESC LIMIT 100
        """,(student['id'],))]
        return {'concepts':concepts,'evidence':evidence,'today':learner.today().isoformat(),
                'recommendation':learner.decide(concepts),
                'diagnostic':diagnostic['state'] if diagnostic else 'available',
                'review_history':review_history,'completed_assessments':completed_assessments}


@router.get('/learner/teacher-insights')
def teacher_insights(account=Depends(current_account)):
    if account['id'] != TEACHER_ID:
        raise HTTPException(403, 'Teacher access is required.')
    # This demo classroom enrolls exactly one real learner.
    cohort = (DEMO_ID,)
    slots = ','.join('?' for _ in cohort)
    with db() as conn:
        concepts = [dict(row) for row in conn.execute(f"""
            SELECT c.id,c.title,cc.chapter_id,COUNT(m.estimate) AS assessed,ROUND(AVG(m.estimate)) AS estimate,
              COALESCE(SUM(CASE WHEN m.estimate < 50 THEN 1 ELSE 0 END),0) AS weak
            FROM concepts c LEFT JOIN chapter_concepts cc ON cc.concept_id=c.id
            LEFT JOIN concept_mastery m ON m.concept_id=c.id AND m.student_id IN ({slots})
            GROUP BY c.id,cc.chapter_id ORDER BY c.rowid
        """,cohort)]
        categories = [dict(row) for row in conn.execute(f"""
            SELECT category, COUNT(*) AS count FROM learner_attempts
            WHERE student_id IN ({slots}) AND category IS NOT NULL AND resolved_by IS NULL
            GROUP BY category ORDER BY count DESC,category
        """,cohort)]
        for row in categories:
            row['label'] = learner.LABELS[row['category']]
        performance = [dict(row) for row in conn.execute(f"""
            SELECT outcome, COUNT(*) AS count FROM learner_attempts WHERE student_id IN ({slots})
            GROUP BY outcome
        """,cohort)]
        chapters = []
        for chapter in curriculum.CHAPTERS:
            members = [c for c in concepts if c['chapter_id'] == chapter['id']
                       and c['id'] in curriculum.CONCEPT_BY_ID]
            chapters.append({'id': chapter['id'], 'title': chapter['title'], 'concepts': len(members),
                             'assessed': sum(c['assessed'] > 0 for c in members),
                             'weak': sum(c['weak'] > 0 for c in members)})
        actual = profile(conn, DEMO_ID)
        assessed = [c['estimate'] for c in concepts if c['estimate'] is not None]
        roster = [{'id': DEMO_ID, 'name': actual['name'], 'synthetic': False,
                   'mastery': round(sum(assessed) / len(assessed)) if assessed else None,
                   'assessed': len(assessed), 'chapters': chapters, 'concepts': concepts,
                   'performance': performance, 'misconceptions': categories}]
        curriculum_concepts = [c for c in concepts if c['id'] in curriculum.CONCEPT_BY_ID]
        for index, (name, estimate, count) in enumerate([
            ('Aarav Mehta', 72, 21), ('Diya Patel', 81, 27), ('Kabir Rao', 59, 16),
            ('Meera Iyer', 76, 24), ('Rohan Das', 64, 18), ('Sara Khan', 85, 31),
        ], 1):
            # Demo profiles draw from a deterministic subset of curriculum concepts.
            positions = sorted(range(len(curriculum_concepts)),
                               key=lambda p: (p * (17 + 2 * index) + index * 7) % 61)
            evidence = {
                curriculum_concepts[p]['id']: min(100, estimate + (p * 11 % 43) - 21)
                for p in positions[:count]
            }
            detail = [
                {**c, 'estimate': evidence.get(c['id']), 'assessed': int(c['id'] in evidence),
                 'weak': int(evidence.get(c['id'], 100) < 50)}
                for c in curriculum_concepts
            ]
            chapter_detail = [
                {**chapter,
                 'assessed': sum(c['assessed'] for c in detail if c['chapter_id'] == chapter['id']),
                 'weak': sum(c['weak'] for c in detail if c['chapter_id'] == chapter['id'])}
                for chapter in chapters
            ]
            correct = round(sum(evidence.values()) / 100)
            roster.append({'id': f'demo-{index}', 'name': name, 'synthetic': True,
                           'mastery': round(sum(evidence.values()) / len(evidence)),
                           'assessed': len(evidence), 'chapters': chapter_detail,
                           'concepts': detail,
                           'performance': [{'outcome': 'correct', 'count': correct},
                                           {'outcome': 'incorrect', 'count': len(evidence) - correct}]})
        estimates = [p['mastery'] for p in roster if p['mastery'] is not None]
        return {'learners':len(roster),'roster':roster,'class_average':round(sum(estimates) / len(estimates)),
                'concepts':concepts,'chapters':chapters,
                'misconceptions':categories,'performance':performance}


@router.post('/learner/assessments')
def open_assessment(body: AssessmentRequest, student=Depends(current_student)):
    scoped = ('subject_diagnostic', 'chapter_diagnostic', 'chapter_quiz', 'concept_quiz')
    if body.kind not in ('diagnostic','practice','review', *scoped):
        raise HTTPException(422, 'Choose a supported assessment type.')
    sid = student['id']
    with db() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if body.kind == 'diagnostic':
            existing = conn.execute("""
                SELECT * FROM assessment_sessions WHERE student_id=? AND kind='diagnostic'
                ORDER BY rowid DESC LIMIT 1
            """,(sid,)).fetchone()
            if existing:
                if existing['state'] == 'skipped':
                    conn.execute("UPDATE assessment_sessions SET state='open' WHERE id=?", (existing['id'],))
                    existing = assessment_for(conn,sid,existing['id'])
                if existing['state'] == 'completed':
                    return assessment_result(conn, sid, existing)
                return assessment_document(conn, existing)
            question_ids = learner.DIAGNOSTIC
        elif body.kind in ('subject_diagnostic', 'chapter_diagnostic', 'chapter_quiz'):
            chapter = curriculum.CHAPTER_BY_ID.get(body.chapter_id)
            if body.kind != 'subject_diagnostic' and chapter is None:
                raise HTTPException(404, 'Chapter not found.')
            if chapter is None:
                question_ids = tuple('class10-' + ch['concepts'][0]['id'] for ch in curriculum.CHAPTERS)
            else:
                concepts = chapter['concepts']
                sample = concepts[:3] if body.kind == 'chapter_diagnostic' else concepts
                question_ids = tuple('class10-' + c['id'] for c in sample)
        else:
            concepts = learner.graph(conn,sid)
            concept = next((c for c in concepts if c['id']==body.concept_id), None)
            if concept is None:
                raise HTTPException(404, 'Concept not found.')
            if body.kind == 'review' and not concept['due_on']:
                raise HTTPException(409, 'Practice this concept before starting a review.')
            action = learner.decide(concepts,concept['id'])
            question_ids = (learner.choose_question(conn,sid,concept['id'],action['action'])['id'],)
        assessment_id = str(uuid4())
        conn.execute("""
            INSERT INTO assessment_sessions(id,student_id,kind,question_ids,created_at,purpose) VALUES (?,?,?,?,?,?)
        """,(assessment_id,sid,'practice' if body.kind in scoped else body.kind,
             json.dumps(question_ids),learner.now().isoformat(),body.kind if body.kind in scoped else None))
        return assessment_document(conn, assessment_for(conn,sid,assessment_id))


@router.post('/learner/targeted-practice', status_code=201)
async def targeted_practice(body: TargetedRequest | None = None, student=Depends(current_student)):
    sid = student['id']
    with db() as conn:
        concepts = learner.graph(conn, sid)
        if body and not any(c['id']==body.concept_id for c in concepts):
            raise HTTPException(404, 'Concept not found.')
        decision = learner.decide(concepts, body.concept_id if body else None)
        target = next(c for c in concepts if c['id']==decision['concept_id'])
        fallback = learner.calibrated_question(conn, sid, target)
    # Provider I/O runs outside the database transaction.
    question = ({**fallback, 'objective': target['description'], 'source': 'bank'}
                if student.get('managed') else await generate_or_fallback(fallback, target['description']))
    assessment_id = str(uuid4())
    with db() as conn:
        conn.execute("""
            INSERT INTO assessment_sessions(id,student_id,kind,question_ids,created_at) VALUES (?,?,?,?,?)
        """, (assessment_id,sid,'practice',json.dumps([question['id']]),learner.now().isoformat()))
        conn.execute('INSERT INTO targeted_questions VALUES (?,?,?,?)',
                     (assessment_id,json.dumps(question),target['title'],decision['reason']))
        return assessment_document(conn, assessment_for(conn,sid,assessment_id))


def assessment_result(conn, sid, row):
    result = assessment_document(conn, row)
    result['attempts'] = [
        {**dict(attempt),
         'evaluation_method': question.get('evaluation_method', 'deterministic_bank'),
         'objective': question.get('objective'),
         'reasoning_verified': attempt['quality'] == 'supported'}
        for question in assessment_questions(conn, row)[0]
        if (attempt := conn.execute("""
            SELECT concept_id,prompt,answer,reasoning,outcome,quality,category,explanation
            FROM learner_attempts WHERE student_id=? AND source_key=?
        """,(sid,f"assessment:{row['id']}:{question['id']}")).fetchone()) is not None
    ]
    concepts = learner.graph(conn,sid)
    result['recommendation'] = learner.decide(concepts)
    result['concepts'] = [c for c in concepts if c['id'] in {a['concept_id'] for a in result['attempts']}]
    return result


@router.post('/learner/assessments/{assessment_id}/submit')
def submit_assessment(assessment_id: str, body: AssessmentSubmission, student=Depends(current_student)):
    sid = student['id']
    with db() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = assessment_for(conn,sid,assessment_id)
        if row['state']=='completed':
            return assessment_result(conn,sid,row)
        if row['state']!='open':
            raise HTTPException(409, 'This assessment was skipped.')
        questions, _ = assessment_questions(conn, row)
        by_id = {question['id']: question for question in questions}
        expected = set(by_id)
        if len(body.answers)!=len(expected) or {a.id for a in body.answers}!=expected or any(
            not a.answer.strip() for a in body.answers
        ):
            raise HTTPException(422, 'Answer each question once before submitting.')
        for answer in body.answers:
            learner.record(conn,sid,f'assessment:{assessment_id}:{answer.id}',row['purpose'] or row['kind'],
                           by_id[answer.id],answer.answer.strip(),answer.reasoning.strip())
        conn.execute("UPDATE assessment_sessions SET state='completed' WHERE id=?",(assessment_id,))
        return assessment_result(conn,sid,assessment_for(conn,sid,assessment_id))


@router.post('/learner/assessments/{assessment_id}/skip')
def skip_assessment(assessment_id: str, student=Depends(current_student)):
    with db() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = assessment_for(conn,student['id'],assessment_id)
        if row['kind']!='diagnostic' or row['state']=='completed':
            raise HTTPException(409, 'This assessment cannot be skipped.')
        conn.execute("UPDATE assessment_sessions SET state='skipped' WHERE id=? AND state='open'",(assessment_id,))
        return {'state':'skipped'}


@router.post('/demo/sign-in')
def sign_in(body: SignIn):
    if os.getenv('LESSA_MANAGED_AUTH') == 'true':
        raise HTTPException(404, 'Demo sign-in is unavailable in this environment.')
    password = body.password.get_secret_value()
    if len(password) > 256:
        raise HTTPException(401, 'Email or password is incorrect.')
    with db() as conn:
        email = body.email.strip().casefold()
        account_id = {DEMO_EMAIL: DEMO_ID, TEACHER_EMAIL: TEACHER_ID}.get(email)
        row = conn.execute('SELECT * FROM students WHERE id=?', (account_id,)).fetchone()
        if row is None or not hmac.compare_digest(
            row['passcode_hash'], passcode_hash(password, row['salt']),
        ):
            raise HTTPException(401, 'Email or password is incorrect.')
        token = secrets.token_urlsafe(32)
        conn.execute(f'DELETE FROM credentials WHERE expires_at<={NOW}')
        conn.execute("""
            INSERT INTO credentials VALUES (?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now','+30 days'))
        """, (digest(token), account_id))
        return {'token': token, 'student': profile(conn, account_id)}


def profile(conn, student_id):
    student = dict(conn.execute("""
        SELECT s.id, s.name, s.created_at, p.email, p.initials, p.academic_level, p.goal
        FROM students s JOIN student_profiles p ON p.student_id=s.id WHERE s.id=?
    """, (student_id,)).fetchone())
    student['enrolled_subjects'] = [dict(row) for row in conn.execute("""
        SELECT s.id,s.name FROM subjects s JOIN enrollments e ON e.subject_id=s.id
        WHERE e.student_id=? ORDER BY s.name
    """, (student_id,))]
    student['role'] = 'teacher' if student_id == TEACHER_ID else 'student'
    student['activity'] = dict(conn.execute("""
        SELECT COUNT(*) AS saved_lessons,
               COALESCE(SUM(CASE WHEN preview IS NOT NULL THEN 1 ELSE 0 END),0) AS lessons_with_activity,
               MAX(CASE WHEN preview IS NOT NULL THEN updated_at END) AS last_activity
        FROM (""" + THREADS + " WHERE t.student_id=?) AS student_threads", (student_id,)).fetchone())
    student['checks'] = dict(conn.execute("""
        SELECT COUNT(*) AS answered,
               COALESCE(SUM(CASE WHEN a.outcome='correct' THEN 1 ELSE 0 END),0) AS correct
        FROM check_attempts a JOIN lesson_runs r ON r.id=a.run_id JOIN threads t ON t.id=r.thread_id
        WHERE t.student_id=? AND a.outcome IN ('correct','incorrect','partial')
    """, (student_id,)).fetchone())
    return student


@router.get('/me')
def me(response: Response, student=Depends(current_account)):
    with db() as conn:
        if student.get('managed'):
            from .identity import account_document, auth_response
            auth_response(response)
            return account_document(conn, student)
        return profile(conn, student['id'])


@router.delete('/me/session', status_code=204)
def sign_out(token: str = Depends(bearer)):
    with db() as conn:
        conn.execute('DELETE FROM credentials WHERE digest=?', (digest(token),))
    return Response(status_code=204)


@router.get('/catalog')
def catalog(student=Depends(current_student)):
    with db() as conn:
        return [
            {**dict(subject), 'teacher': subject_teacher(conn, subject['id']).public(), 'topics': [dict(t) for t in conn.execute(
                "SELECT id, name FROM topics WHERE subject_id=? AND id IN ('pythagoras','linear','forces') ORDER BY rowid",
                (subject['id'],)
            )], 'chapters': chapter_catalog(conn, subject['id'])}
            for subject in conn.execute("""
                SELECT s.id,s.name FROM subjects s JOIN enrollments e ON s.id=e.subject_id
                WHERE e.student_id=?
                ORDER BY CASE s.id WHEN 'math' THEN 0 WHEN 'physics' THEN 1 ELSE 2 END, s.name
            """, (student['id'],))
        ]


def chapter_catalog(conn, subject_id):
    chapters = {row['id']: {**row, 'concepts': []} for row in conn.execute(
        'SELECT * FROM chapters WHERE subject_id=? ORDER BY display_order', (subject_id,),
    )}
    if not chapters:
        return []
    prerequisites = learner.prerequisite_map(conn)
    assessed = {q['concept_id'] for q in learner.BANK.values()}
    for row in conn.execute("""SELECT c.id,c.title,c.description,c.difficulty,cc.*
                               FROM chapter_concepts cc JOIN concepts c ON c.id=cc.concept_id
                               JOIN chapters ch ON ch.id=cc.chapter_id
                               WHERE ch.subject_id=? ORDER BY cc.display_order""", (subject_id,)):
        concept = dict(row)
        for key in ('objectives', 'board_capabilities'):
            concept[key] = json.loads(concept[key])
        concept['prerequisites'] = prerequisites.get(row['id'], [])
        concept['assessment_available'] = row['id'] in assessed
        chapters[row['chapter_id']]['concepts'].append(concept)
    return list(chapters.values())


def owned_thread(conn, student_id, thread_id):
    result = conn.execute(THREADS + ' WHERE t.student_id=? AND t.id=?',
                          (student_id, thread_id)).fetchone()
    if result is None:
        raise HTTPException(404, 'Learning thread not found.')
    return dict(result)


@router.post('/threads', status_code=201)
def create_thread(body: NewThread, student=Depends(current_student)):
    with db() as conn:
        chapter_id, concept_id = body.chapter_id, body.concept_id
        if chapter_id and chapter_id not in curriculum.CHAPTER_BY_ID:
            raise HTTPException(404, 'Chapter not found.')
        concept = conn.execute("""SELECT c.id,c.topic_id,c.title,cc.chapter_id FROM concepts c
                                  JOIN chapter_concepts cc ON cc.concept_id=c.id
                                  WHERE c.id=?""", (concept_id or body.topic_id,)).fetchone()
        if concept_id and (concept is None or (chapter_id and chapter_id != concept['chapter_id'])):
            raise HTTPException(422, 'Choose a concept from this chapter.')
        if concept:
            chapter_id, concept_id = concept['chapter_id'], concept['id']
        structured_topic = (concept['topic_id'] if concept else chapter_id) or body.topic_id
        if structured_topic and structured_topic.startswith('open-'):
            raise HTTPException(422, 'Start an open conversation by selecting a subject.')
        topic_id = structured_topic or (scope_topic(body.subject_id) if body.subject_id else 'general-math')
        topic = conn.execute("""
            SELECT t.name,t.subject_id FROM topics t JOIN enrollments e ON e.subject_id=t.subject_id
            WHERE t.id=? AND e.student_id=?
        """, (topic_id, student['id'])).fetchone()
        if topic is None:
            raise HTTPException(404, 'Topic not found.')
        if body.subject_id and body.subject_id != topic['subject_id']:
            raise HTTPException(422, 'Choose a topic in this subject.')
        thread_id = str(uuid4())
        title = (body.title or '').strip() or (concept['title'] if concept else topic['name'])
        conn.execute('''INSERT INTO threads(id,student_id,topic_id,last_topic,chapter_id,concept_id,title)
                        VALUES (?,?,?,?,?,?,?)''',
                     (thread_id, student['id'], topic_id, concept['title'] if concept else topic['name'],
                      chapter_id, concept_id, title))
        return owned_thread(conn, student['id'], thread_id)


@router.get('/threads')
def list_threads(subject: str | None = None, chapter_id: str | None = None,
                 archived: bool = False, student=Depends(current_student)):
    with db() as conn:
        return [dict(t) for t in conn.execute(
            THREADS + ' WHERE t.student_id=? AND (CAST(? AS TEXT) IS NULL OR c.subject_id=?)'
            ' AND (CAST(? AS TEXT) IS NULL OR t.chapter_id=?) AND (t.archived_at IS NOT NULL)=?'
            ' ORDER BY t.updated_at DESC, t.rowid DESC',
            (student['id'], subject, subject, chapter_id, chapter_id, archived)
        )]


@router.patch('/threads/{thread_id}')
def update_thread(thread_id: str, body: ThreadUpdate, student=Depends(current_student)):
    with db() as conn:
        thread = owned_thread(conn, student['id'], thread_id)
        if body.title is not None:
            if not body.title.strip():
                raise HTTPException(422, 'Enter a conversation title.')
            conn.execute('UPDATE threads SET title=? WHERE id=?', (body.title.strip(), thread_id))
        if body.archived is not None:
            if body.archived and thread_id in ACTIVE_RUNS:
                raise HTTPException(409, 'End the class before archiving it.')
            conn.execute('UPDATE threads SET archived_at=? WHERE id=?',
                         (learner.now().isoformat() if body.archived else None, thread_id))
        return owned_thread(conn, student['id'], thread['id'])


def board_document(conn, thread_id):
    events = [json.loads(row['payload']) for row in conn.execute(
        'SELECT payload FROM board_events WHERE thread_id=? ORDER BY revision', (thread_id,)
    )]
    return {'revision': events[-1]['revision'] if events else 0, 'events': events}


def previous_context(conn, thread_id):
    saved = conn.execute('SELECT context FROM threads WHERE id=?', (thread_id,)).fetchone()
    return json.loads(saved['context'])


def recent_messages(conn, thread_id):
    messages = conn.execute(
        'SELECT role,text FROM messages WHERE thread_id=? ORDER BY id DESC LIMIT 6', (thread_id,)
    ).fetchall()
    return [{'role': m['role'], 'text': m['text'][:350]} for m in reversed(messages)]


def subject_learning_context(conn, student_id, subject_id):
    checks = [dict(row) for row in conn.execute("""
        SELECT ca.question,ca.outcome FROM check_attempts ca
        JOIN lesson_runs r ON r.id=ca.run_id JOIN threads t ON t.id=r.thread_id
        JOIN topics c ON c.id=t.topic_id WHERE t.student_id=? AND c.subject_id=?
        ORDER BY r.rowid DESC, ca.ordinal DESC LIMIT 5
    """, (student_id, subject_id))]
    mastery = [dict(row) for row in conn.execute("""
        SELECT c.title,m.estimate,m.confidence FROM concept_mastery m
        JOIN concepts c ON c.id=m.concept_id JOIN topics t ON t.id=c.topic_id
        WHERE m.student_id=? AND t.subject_id=? ORDER BY m.assessed_at DESC,c.title LIMIT 5
    """, (student_id, subject_id))]
    return {'recent_checks': checks, 'recent_mastery': mastery}


def lesson_recap(conn, thread, learning):
    """Bounded saved evidence, without generating or persisting a chat turn."""
    messages = [dict(row) for row in conn.execute(
        'SELECT id,role,text FROM messages WHERE thread_id=? ORDER BY id DESC LIMIT 6',
        (thread['id'],))]
    if not any(m['role'] == 'student' for m in messages):
        return None
    excerpts = []
    for role, label in (('student', 'You last asked'), ('tutor', 'Saved teacher response')):
        message = next((m for m in messages if m['role'] == role), None)
        if message:
            text = message['text'].strip()
            excerpts.append({'message_id': message['id'], 'label': label,
                             'text': text[:240] + ('…' if len(text) > 240 else '')})
    checks = [dict(row) for row in conn.execute("""
        SELECT ca.question,ca.outcome FROM check_attempts ca
        JOIN lesson_runs r ON r.id=ca.run_id
        WHERE r.thread_id=? ORDER BY r.rowid DESC,ca.ordinal DESC LIMIT 1
    """, (thread['id'],))]
    decision = (learning or {}).get('decision')
    evidence = (learning or {}).get('evidence', [])
    return {'version': 1, 'excerpts': excerpts, 'checks': checks,
            'pending_reply': messages[0]['role'] == 'student',
            'assessment': evidence[0] if evidence else None,
            'recommendation': decision,
            'practice_concept_id': decision['concept_id'] if decision and (learning or {}).get('question') else None}


@router.get('/threads/{thread_id}')
def get_thread(thread_id: str, student=Depends(current_student)):
    with db() as conn:
        thread = owned_thread(conn, student['id'], thread_id)
        messages = conn.execute(
            'SELECT id,role,text,created_at FROM messages WHERE thread_id=? ORDER BY id', (thread_id,)
        )
        runs = conn.execute(
            'SELECT id,mode,started_at,ended_at,summary FROM lesson_runs WHERE thread_id=? ORDER BY rowid DESC',
            (thread_id,)
        )
        learning = (
            subject_learning_context(conn, student['id'], thread['subject_id'])
            if thread['topic_id'] is None else
            learner.thread_context(conn, student['id'], thread['topic_id'],
                                   thread['chapter_id'], thread['concept_id'])
        )
        return {**thread, 'teacher': subject_teacher(conn, thread['subject_id']).public(),
                'messages': [dict(m) for m in messages],
                'demo_mode': scripted_teaching(student.get('managed')),
                'context': previous_context(conn, thread_id), 'runs': [dict(r) for r in runs],
                'board': board_document(conn, thread_id),
                'learner': learning, 'recap': lesson_recap(conn, thread, learning)}


@router.get('/threads/{thread_id}/board')
def get_board(thread_id: str, student=Depends(current_student)):
    with db() as conn:
        owned_thread(conn, student['id'], thread_id)
        return board_document(conn, thread_id)


@router.post('/threads/{thread_id}/runs/{run_id}/complete')
async def complete_run(thread_id: str, run_id: str, student=Depends(current_student)):
    with db() as conn:
        owned_thread(conn, student['id'], thread_id)
        if ACTIVE_RUNS.get(thread_id) == run_id:
            raise HTTPException(409, 'Close the lesson connection before completing this run.')
        row = conn.execute('SELECT * FROM lesson_runs WHERE id=? AND thread_id=?', (run_id, thread_id)).fetchone()
        if row is None:
            raise HTTPException(404, 'Lesson run not found.')
        if row['ended_at'] is None:
            end_run(conn, run_id)
        return dict(conn.execute('SELECT * FROM lesson_runs WHERE id=?', (run_id,)).fetchone())


def end_run(conn, run_id):
    conn.execute(f"""
        UPDATE lesson_runs SET ended_at={NOW}, summary=COALESCE(summary,'No completed interaction was recorded.')
        WHERE id=? AND ended_at IS NULL
    """, (run_id,))


class LessonRun:
    """One transient connection writing to a durable learning thread."""

    def __init__(self, thread_id, run_id, mode):
        self.thread_id = thread_id
        self.id = run_id
        self.student = ''
        self.spoken = ''
        self.tutor = ''
        self.requested_end = False
        with db() as conn:
            conn.execute(f"""
                UPDATE lesson_runs SET ended_at={NOW}, summary=COALESCE(summary,'Connection ended before completion.')
                WHERE thread_id=? AND ended_at IS NULL
            """, (thread_id,))
            self.board = board_document(conn, thread_id)
            self.context = previous_context(conn, thread_id)
            self.context['recent_messages'] = recent_messages(conn, thread_id)
            thread = conn.execute('''SELECT t.student_id,t.topic_id,t.chapter_id,t.concept_id,c.subject_id
                                     FROM threads t JOIN topics c ON c.id=t.topic_id WHERE t.id=?''',
                                  (thread_id,)).fetchone()
            self.student_id, self.topic_id = thread['student_id'], thread['topic_id']
            self.chapter_id, self.concept_id = thread['chapter_id'], thread['concept_id']
            self.teacher = subject_teacher(conn, thread['subject_id'])
            self.open_subject = self.topic_id == scope_topic(self.teacher.subject_id)
            if self.open_subject:
                self.context['recent_subject_classes'] = [dict(row) for row in conn.execute("""
                    SELECT t.last_topic, (SELECT r.summary FROM lesson_runs r
                        WHERE r.thread_id=t.id AND r.summary LIKE 'Topic:%'
                        ORDER BY r.rowid DESC LIMIT 1) AS summary
                    FROM threads t JOIN topics c ON c.id=t.topic_id
                    WHERE t.student_id=? AND c.subject_id=? AND t.archived_at IS NULL AND t.id<>?
                      AND EXISTS (SELECT 1 FROM messages m WHERE m.thread_id=t.id AND m.role='student')
                    ORDER BY t.updated_at DESC,t.rowid DESC LIMIT 3
                """, (self.student_id, self.teacher.subject_id, thread_id))]
            self.learner = self.learning_context(conn)
            conn.execute('INSERT INTO lesson_runs(id,thread_id,mode) VALUES (?,?,?)',
                         (run_id, thread_id, mode))

    def board_items(self):
        items = {}
        for event in self.board['events']:
            action, item_id = event['action'], event.get('id')
            if action == 'clear':
                items.clear()
            elif action == 'remove':
                items.pop(item_id, None)
            elif item_id and action == 'draw':
                items[item_id] = f"draw:{event['element']['kind']}"
            elif item_id and action in ('triangle', 'heading', 'note', 'equation'):
                items[item_id] = action
        return items

    def save_board(self, events):
        if not events:
            return
        with db() as conn:
            for event in events:
                if event['action'] == 'clear':
                    conn.execute('DELETE FROM board_events WHERE thread_id=?', (self.thread_id,))
                conn.execute('INSERT INTO board_events VALUES (?,?,?)',
                             (self.thread_id, event['revision'], json.dumps(event)))
            conn.execute(f'UPDATE threads SET updated_at={NOW} WHERE id=?', (self.thread_id,))
            committed_board = board_document(conn, self.thread_id)
        self.board = committed_board

    def finish_turn(self, teaching, *, interrupted=False):
        student = self.student or self.spoken
        tutor = '' if interrupted else self.tutor
        self.student = self.spoken = self.tutor = ''
        if not (student.strip() or tutor.strip()):
            return
        saved = {key: value for key, value in self.context.items() if key != 'recent_messages'}
        saved.update(topic=teaching.topic, level=teaching.level)
        if teaching.objective:
            saved['objective'] = teaching.objective
        for key, values in (
            ('concepts', list(teaching.concepts)),
            ('misconceptions', [list(pair) for pair in teaching.confusion]),
            ('checks', [asdict(result) for result in teaching.results]),
        ):
            combined = saved.get(key, []).copy()
            for value in values:
                if value in combined:
                    combined.remove(value)
                combined.append(value)
            if combined:
                saved[key] = combined[-3:]
        self.context.update(saved)
        with db() as conn:
            conn.executemany('INSERT INTO messages(run_id,thread_id,role,text) VALUES (?,?,?,?)', [
                (self.id, self.thread_id, role, text.strip()) for role, text in
                (('student', student), ('tutor', tutor)) if text.strip()
            ])
            conn.executemany('INSERT OR IGNORE INTO check_attempts VALUES (?,?,?,?,?)', [
                (self.id, ordinal, result.question, result.response, result.outcome)
                for ordinal, result in enumerate(
                    teaching.results, start=teaching.check_count - len(teaching.results) + 1,
                )
            ])
            self.record_checks(conn, teaching)
            conn.execute(f"""
                UPDATE threads SET last_topic=?,level=?,context=?,updated_at={NOW} WHERE id=?
            """, (teaching.topic, teaching.level, json.dumps(saved), self.thread_id))
            summary = f'Topic: {teaching.topic}.'
            if teaching.objective:
                summary += f' Objective: {teaching.objective}.'
            if teaching.results:
                summary += f' Latest check: {teaching.results[-1].outcome}.'
            conn.execute('UPDATE lesson_runs SET summary=? WHERE id=?', (summary, self.id))

    def record_checks(self, conn, teaching):
        for ordinal, result in enumerate(
            teaching.results, start=teaching.check_count - len(teaching.results) + 1,
        ):
            learner.record_check(conn, self.student_id, self.topic_id, f'lesson:{self.id}:{ordinal}',
                                 result.question,result.response,result.outcome,result.reasoning_category)
        self.learner = self.learning_context(conn)

    def learning_context(self, conn):
        if self.open_subject:
            return subject_learning_context(conn, self.student_id, self.teacher.subject_id)
        if self.topic_id in ('pythagoras', 'linear'):
            return learner.thread_context(conn, self.student_id, self.topic_id)
        return learner.thread_context(conn, self.student_id, self.topic_id, self.chapter_id, self.concept_id)

    def refresh_learner(self):
        with db() as conn:
            self.learner = self.learning_context(conn)
        return self.learner

    def close(self, teaching):
        try:
            self.finish_turn(teaching, interrupted=True)
        finally:
            with db() as conn:
                end_run(conn, self.id)
