from unittest.mock import Mock

import pytest
from psycopg.conninfo import conninfo_to_dict, make_conninfo

import preflight_pooler


@pytest.fixture
def candidate(tmp_path):
    ca = tmp_path / 'ca.crt'
    ca.touch()
    return make_conninfo(host='aws-0-fixture.pooler.supabase.com', port=5432,
                        user='lessa_runtime.abcdefghijklmnopqrst', password='synthetic-secret',
                        dbname='postgres', sslmode='verify-full', sslrootcert=str(ca))


@pytest.mark.parametrize('override', [
    {'port': '6543'}, {'host': 'db.abcdefghijklmnopqrst.supabase.co'},
    {'user': 'postgres.abcdefghijklmnopqrst'}, {'user': 'lessa_runtime'},
    {'user': 'lessa_runtime.otherprojectabcdefgh'}, {'sslmode': 'require'},
    {'sslrootcert': 'relative.crt'}, {'hostaddr': '192.0.2.1'},
])
def test_rejects_unsafe_or_wrong_project_before_connect(candidate, override, monkeypatch):
    connect = Mock()
    monkeypatch.setattr(preflight_pooler, 'Postgres', connect)
    with pytest.raises(ValueError):
        preflight_pooler.check(make_conninfo(candidate, **override), 'abcdefghijklmnopqrst')
    connect.assert_not_called()


def test_checks_real_role_with_readonly_tls_connection(candidate, monkeypatch):
    database = Mock()
    database.connection.pgconn.ssl_in_use = True
    connect = Mock(return_value=database)
    monkeypatch.setattr(preflight_pooler, 'Postgres', connect)
    preflight_pooler.check(candidate, 'abcdefghijklmnopqrst')
    settings = conninfo_to_dict(connect.call_args.args[0])
    assert settings['sslmode'] == 'verify-full'
    assert settings['sslrootcert'] == conninfo_to_dict(candidate)['sslrootcert']
    assert settings['options'] == '-c default_transaction_read_only=on -c statement_timeout=10000'
    database.check_runtime_role.assert_called_once_with('lessa_runtime')
    database.check_private_schema.assert_called_once_with(managed=True)
    database.connection.rollback.assert_called_once()
    database.close.assert_called_once()


def test_failed_role_check_still_rolls_back_and_closes(candidate, monkeypatch):
    database = Mock()
    database.connection.pgconn.ssl_in_use = True
    database.check_runtime_role.side_effect = RuntimeError('wrong role')
    monkeypatch.setattr(preflight_pooler, 'Postgres', Mock(return_value=database))
    with pytest.raises(RuntimeError):
        preflight_pooler.check(candidate, 'abcdefghijklmnopqrst')
    database.check_private_schema.assert_not_called()
    database.connection.rollback.assert_called_once()
    database.close.assert_called_once()


def test_cli_does_not_disclose_connection_errors(monkeypatch, capsys):
    monkeypatch.setenv('LESSA_SESSION_POOLER_URL', 'synthetic-secret')
    monkeypatch.setenv('LESSA_SUPABASE_PROJECT_REF', 'abcdefghijklmnopqrst')
    monkeypatch.setattr(preflight_pooler, 'check', Mock(side_effect=RuntimeError('synthetic-secret')))
    assert preflight_pooler.main() == 1
    assert 'synthetic-secret' not in capsys.readouterr().err
