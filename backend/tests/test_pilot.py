import os

import pytest
from cryptography.fernet import Fernet
from psycopg.conninfo import make_conninfo

from pilot import configure


@pytest.fixture
def pilot_settings(tmp_path, monkeypatch):
    ca = tmp_path / 'fixture-ca.crt'
    ca.touch()
    settings = {
        'LESSA_AUTH_ORIGIN': 'https://pilot.fixture.test',
        'DATABASE_URL': make_conninfo(host='db.fixture.test', sslmode='verify-full', sslrootcert=str(ca)),
        'SUPABASE_URL': 'https://identity.fixture.test',
        'SUPABASE_PUBLISHABLE_KEY': 'synthetic',
        'SUPABASE_SECRET_KEY': 'synthetic',
        'LESSA_SESSION_ENCRYPTION_KEY': Fernet.generate_key().decode(),
    }
    # Track variables that configure sets so the test cannot alter other fixtures.
    for key in ('PYTHON_DOTENV_DISABLED', 'LESSA_POSTGRES_MIGRATE', 'LESSA_POSTGRES_REQUIRE_VERIFY_FULL',
                'LESSA_POSTGRES_RUNTIME_ROLE', 'LESSA_MANAGED_AUTH', 'LESSA_ALLOWED_ORIGINS',
                'LESSA_ALLOW_LEGACY_WS', 'LESSA_IDENTITY_FIXTURE', 'LESSA_TEACHER_STUDIO', 'DEMO_MODE',
                'LESSA_DB_PATH', 'GEMINI_API_KEY', 'LIVEAVATAR_API_KEY', 'LESSA_MANAGED_LIVE'):
        monkeypatch.delenv(key, raising=False)
        if key not in ('LESSA_DB_PATH', 'GEMINI_API_KEY', 'LIVEAVATAR_API_KEY'):
            monkeypatch.setenv(key, 'false')
    for key, value in settings.items():
        monkeypatch.setenv(key, value)


@pytest.mark.parametrize(('key', 'value', 'message'), [
    ('LESSA_AUTH_ORIGIN', 'http://pilot.fixture.test', 'canonical HTTPS'),
    ('DATABASE_URL', 'host=db.fixture.test sslmode=require', 'verify-full'),
    ('DATABASE_URL', 'host=db.fixture.test sslmode=verify-full', 'sslrootcert'),
    ('LESSA_POSTGRES_MIGRATE', 'true', 'separate migration'),
    ('GEMINI_API_KEY', 'synthetic', 'Teaching provider credentials'),
    ('LIVEAVATAR_API_KEY', 'synthetic', 'Teaching provider credentials'),
    ('LESSA_DB_PATH', 'fixture.sqlite3', 'runtime DSN'),
])
def test_pilot_rejects_unsafe_configuration(pilot_settings, monkeypatch, key, value, message):
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match=message):
        configure()


def test_pilot_forces_scripted_policy(pilot_settings):
    assert configure() == 'pilot.fixture.test'
    assert os.environ['LESSA_ALLOWED_ORIGINS'] == 'https://pilot.fixture.test'
    assert os.environ['LESSA_POSTGRES_RUNTIME_ROLE'] == 'lessa_runtime'
    assert os.environ['LESSA_POSTGRES_REQUIRE_VERIFY_FULL'] == 'true'
    assert os.environ['LESSA_POSTGRES_MIGRATE'] == 'false'
    assert os.environ['DEMO_MODE'] == 'true'
    assert os.environ['LESSA_MANAGED_LIVE'] == 'false'
    assert os.environ['LESSA_ALLOW_LEGACY_WS'] == 'false'


@pytest.mark.parametrize('keys', [
    ('GEMINI_API_KEY',), ('LIVEAVATAR_API_KEY',),
    ('GEMINI_API_KEY', 'LIVEAVATAR_API_KEY'),
])
def test_pilot_names_conflicts_without_exposing_or_removing_secrets(pilot_settings, monkeypatch, keys):
    for key in keys:
        monkeypatch.setenv(key, 'synthetic-secret-' + key)
    with pytest.raises(ValueError) as error:
        configure()
    message = str(error.value)
    for key in ('GEMINI_API_KEY', 'LIVEAVATAR_API_KEY'):
        assert (key in message) == (key in keys)
    assert 'synthetic-secret-' not in message
    for key in keys:
        assert os.environ[key] == 'synthetic-secret-' + key


def test_pilot_accepts_empty_credentials_and_overrides_live_flags(pilot_settings, monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY', '')
    monkeypatch.setenv('LIVEAVATAR_API_KEY', '')
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.setenv('LESSA_TEACHER_STUDIO', 'true')
    assert configure() == 'pilot.fixture.test'
    assert os.environ['DEMO_MODE'] == 'true'
    assert os.environ['LESSA_TEACHER_STUDIO'] == 'false'
    assert os.environ['LESSA_MANAGED_AUTH'] == 'true'
    assert os.environ['PYTHON_DOTENV_DISABLED'] == '1'
