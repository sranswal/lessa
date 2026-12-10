"""Read-only Session Pooler acceptance check; never print the supplied DSN."""
import os
import re
import sys

from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.postgres import Postgres, validate_verified_tls


def validate_pooler(url, project_ref):
    validate_verified_tls(url)
    settings = conninfo_to_dict(url)
    if not re.fullmatch(r'[a-z0-9]{20}', project_ref):
        raise ValueError('Supply the project reference verified in the Supabase dashboard.')
    if (not re.fullmatch(r'[a-z0-9-]+\.pooler\.supabase\.com', settings['host'])
            or settings.get('port') != '5432' or settings.get('hostaddr')):
        raise ValueError('Use the dashboard Session Pooler hostname and port 5432, without hostaddr.')
    if settings.get('user') != f'lessa_runtime.{project_ref}':
        raise ValueError('Use the project-qualified lessa_runtime login, never the owner login.')
    if not settings.get('dbname'):
        raise ValueError('Specify the database from the dashboard connection details.')


def check(url, project_ref):
    validate_pooler(url, project_ref)
    # No dotenv loading, migrations, application startup or data writes. Override
    # connection options so supplied options cannot disable read-only execution.
    readonly_url = make_conninfo(
        url, options='-c default_transaction_read_only=on -c statement_timeout=10000',
        gssencmode='disable',
    )
    database = Postgres(readonly_url)
    try:
        if not database.connection.pgconn.ssl_in_use:
            raise RuntimeError('The pooler connection did not negotiate TLS.')
        database.check_runtime_role('lessa_runtime')
        database.check_private_schema(managed=True)
    finally:
        database.connection.rollback()
        database.close()


def main():
    try:
        check(os.environ['LESSA_SESSION_POOLER_URL'], os.environ['LESSA_SUPABASE_PROJECT_REF'])
    except Exception:
        # libpq errors can include connection details; never echo exception text.
        print('Session Pooler preflight FAILED. Check the dashboard endpoint, runtime credential, '
              'CA trust, hostname verification, restricted role and schema markers.', file=sys.stderr)
        return 1
    print('Session Pooler preflight passed: verified TLS, restricted lessa_runtime and managed schema markers.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
