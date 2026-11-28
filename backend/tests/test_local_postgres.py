"""Credential-free PostgreSQL integration in the job-local Docker service."""
import os

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

from app.postgres import close_pool
from app.workspace import db, initialize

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
