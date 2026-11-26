from unittest.mock import Mock

import psycopg

from app import postgres


def test_checkout_recovers_from_closed_idle_connection(monkeypatch):
    stale = Mock()
    stale.execute.side_effect = psycopg.OperationalError('Connection closed')
    healthy = Mock()
    pool = Mock()
    pool.getconn.side_effect = [stale, healthy]
    monkeypatch.setattr(postgres, 'connection_pool', lambda *_: pool)

    connection = postgres.Postgres('postgresql://localhost/lessa', pooled=True)

    assert connection.connection is healthy
    stale.close.assert_called_once()
    pool.putconn.assert_called_once_with(stale)
    healthy.execute.assert_called_once()
    connection.close()
