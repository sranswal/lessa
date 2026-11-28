import pytest

from app.postgres import Postgres
from app.workspace import postgres_url


def test_postgres_uses_only_canonical_url_and_explicit_sqlite(monkeypatch):
    monkeypatch.setenv('NEON_CONNECTION_STRING', 'retired-sentinel')
    monkeypatch.delenv('LESSA_DB_PATH', raising=False)
    monkeypatch.delenv('DATABASE_URL', raising=False)
    assert postgres_url() is None
    monkeypatch.setenv('DATABASE_URL', 'current-sentinel')
    assert postgres_url() == 'current-sentinel'
    monkeypatch.setenv('LESSA_DB_PATH', 'local-test.sqlite3')
    assert postgres_url() is None


@pytest.mark.parametrize('mode', ['disable', 'allow', 'prefer'])
def test_postgres_rejects_insecure_remote_modes_before_connecting(mode):
    with pytest.raises(ValueError, match='TLS-enforcing'):
        Postgres(f'postgresql://server.example.invalid/db?sslmode={mode}')


def test_loopback_tls_exception_cannot_use_remote_hostaddr():
    with pytest.raises(ValueError, match='TLS-enforcing'):
        Postgres('postgresql://localhost/db?sslmode=disable&hostaddr=192.0.2.1')


def test_secure_runtime_requires_hostname_verification(monkeypatch):
    monkeypatch.setenv('LESSA_POSTGRES_REQUIRE_VERIFY_FULL', 'true')
    with pytest.raises(ValueError, match='sslmode=verify-full'):
        Postgres('postgresql://server.example.invalid/db?sslmode=require')
