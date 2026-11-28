"""Credential-free PostgreSQL integration in the job-local Docker service."""
import os
from copy import copy
from pathlib import Path
from secrets import token_urlsafe

import psycopg
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from psycopg import errors, sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app import identity
from app.main import app
from app.postgres import close_pool
from app.workspace import db, initialize
from identity_fixture import FixtureProvider
from test_identity import HEADERS, assess, classroom, enroll, save_board

pytestmark = pytest.mark.skipif(os.getenv('LESSA_RUN_LOCAL_POSTGRES') != 'true',
                               reason='Requires the dedicated loopback PostgreSQL test service.')


def test_local_migration_tls_selection_privileges_and_rollback(monkeypatch):
    url = os.environ['DATABASE_URL']
    options = conninfo_to_dict(url)
    assert options['host'] == '127.0.0.1' and options['dbname'] == 'lessa_test'
    monkeypatch.delenv('LESSA_DB_PATH', raising=False)
    monkeypatch.setenv('LESSA_MANAGED_AUTH', 'true')
    monkeypatch.setenv('LESSA_POSTGRES_SCHEMA', 'lessa_ci')
    monkeypatch.setenv('LESSA_POSTGRES_MIGRATE', 'true')
    try:
        with psycopg.connect(url) as connection:
            connection.execute('CREATE ROLE anon NOLOGIN')
            connection.execute('CREATE ROLE authenticated NOLOGIN')
        initialize(seed_accounts=False)
        initialize(seed_accounts=False)
        monkeypatch.setenv('LESSA_POSTGRES_MIGRATE', 'false')
        initialize(seed_accounts=False)
        with db() as connection:
            assert connection.execute('SELECT count(*) FROM subjects').fetchone()[0] == 4
            assert connection.execute("SELECT bool_and(rowsecurity) FROM pg_tables WHERE schemaname='lessa_ci'").fetchone()[0]
            assert not connection.execute("SELECT has_schema_privilege('anon','lessa_ci','USAGE')").fetchone()[0]
        with pytest.raises(RuntimeError), db() as connection:
            connection.execute('INSERT INTO subjects (id,name) VALUES (?,?)', ('rolled-back', 'Transaction test'))
            raise RuntimeError('test rollback')
        with db() as connection:
            assert connection.execute("SELECT 1 FROM subjects WHERE id='rolled-back'").fetchone() is None
    finally:
        close_pool()


def test_restricted_runtime_preserves_learning_across_restart(monkeypatch):
    owner = os.environ['DATABASE_URL']
    settings = conninfo_to_dict(owner)
    assert settings['host'] == '127.0.0.1' and settings['dbname'] == 'lessa_test'
    monkeypatch.delenv('LESSA_DB_PATH', raising=False)
    monkeypatch.delenv('LESSA_POSTGRES_RUNTIME_ROLE', raising=False)
    for name, value in {
        'LESSA_MANAGED_AUTH': 'true', 'LESSA_POSTGRES_SCHEMA': 'lessa',
        'LESSA_POSTGRES_MIGRATE': 'true', 'LESSA_AUTH_ORIGIN': HEADERS['Origin'],
        'LESSA_SESSION_ENCRYPTION_KEY': Fernet.generate_key().decode(),
        'SUPABASE_URL': 'http://127.0.0.1:54321', 'SUPABASE_PUBLISHABLE_KEY': 'local-fixture',
        'DEMO_MODE': 'true',
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv('SUPABASE_JWKS_URL', raising=False)
    initialize(seed_accounts=False)
    provision = Path(__file__).resolve().parents[1] / 'runtime_role.sql'
    runtime_password = token_urlsafe(24)
    with psycopg.connect(owner) as conn:
        conn.execute(provision.read_text(encoding='utf-8'))
        conn.execute(sql.SQL('ALTER ROLE lessa_runtime LOGIN PASSWORD {}').format(sql.Literal(runtime_password)))
    tls = {}
    if root := os.getenv('LESSA_TEST_POSTGRES_CA'):
        tls = {'host': 'localhost', 'hostaddr': '127.0.0.1',
               'sslmode': 'verify-full', 'sslrootcert': root}
        monkeypatch.setenv('LESSA_POSTGRES_REQUIRE_VERIFY_FULL', 'true')
    runtime = make_conninfo(owner, user='lessa_runtime', password=runtime_password, **tls)
    monkeypatch.setenv('DATABASE_URL', runtime)
    monkeypatch.setenv('LESSA_POSTGRES_RUNTIME_ROLE', 'lessa_runtime')
    with pytest.raises(RuntimeError, match='migrations'):
        initialize(seed_accounts=False)
    monkeypatch.setenv('LESSA_POSTGRES_MIGRATE', 'false')
    with psycopg.connect(runtime, autocommit=True) as conn:
        assert conn.execute('SELECT current_user').fetchone() == ('lessa_runtime',)
        if tls:
            assert conn.execute('SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone()[0]
        for statement in (
            'CREATE SCHEMA denied',
            'CREATE TABLE lessa.denied (id int)',
            "UPDATE lessa.subjects SET name = 'denied' WHERE false",
            'DELETE FROM lessa.private_schema_migrations WHERE false',
        ):
            with pytest.raises(errors.InsufficientPrivilege):
                conn.execute(statement)

    service = FixtureProvider()
    monkeypatch.setattr(identity, 'provider', lambda: service)
    identity._limiter.clear()
    with TestClient(app) as client:
        student, credentials, _ = enroll(service, client, 'RestrictedRuntime')
        thread = classroom(client, 'Runtime role class')
        board = save_board(client, thread)
        assess(client, False)
        progress = client.get('/api/learner').json()
        assert progress['completed_assessments'] == [{'kind': 'diagnostic', 'count': 1}]
        cookies = [copy(cookie) for cookie in client.cookies.jar]
    with TestClient(app) as client:
        for cookie in cookies:
            client.cookies.jar.set_cookie(cookie)
        assert client.get('/api/me').json()['id'] == student['id']
        restored = client.get(f'/api/threads/{thread}').json()
        assert restored['board'] == board and restored['messages']
        assert client.get('/api/learner').json()['evidence'] == progress['evidence']
        deletion = client.post('/api/auth/delete', headers=HEADERS,
                               json={**credentials, 'confirmation': 'DELETE'})
        assert deletion.status_code == 202
        assert client.get('/api/me').status_code == 401
    with db() as conn:
        assert conn.execute('SELECT 1 FROM students WHERE id=?', (student['id'],)).fetchone() is None


def test_loopback_tls_trust_and_hostname(monkeypatch):
    root = os.getenv('LESSA_TEST_POSTGRES_CA')
    wrong_root = os.getenv('LESSA_TEST_POSTGRES_WRONG_CA')
    if not root or not wrong_root:
        pytest.skip('Requires a TLS-enabled disposable PostgreSQL fixture and two CA paths.')
    from app.postgres import Postgres

    url = os.environ['DATABASE_URL']
    options = conninfo_to_dict(url)
    assert options['host'] == '127.0.0.1' and options['dbname'] == 'lessa_test'
    monkeypatch.setenv('LESSA_POSTGRES_REQUIRE_VERIFY_FULL', 'true')
    def connect(host, cert):
        return Postgres(make_conninfo(url, host=host, hostaddr='127.0.0.1',
                                      sslmode='verify-full', sslrootcert=cert))

    connection = connect('localhost', root)
    try:
        assert connection.execute('SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone()[0]
    finally:
        connection.close()
    for host, cert in (('localhost', wrong_root), ('mismatch.invalid', root)):
        with pytest.raises(psycopg.OperationalError):
            connect(host, cert)
