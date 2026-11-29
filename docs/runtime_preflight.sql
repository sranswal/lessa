-- Run using psql -X -v ON_ERROR_STOP=1, first as the migration owner and
-- again with the candidate runtime login. Outputs contain only metadata.
BEGIN READ ONLY;
SET LOCAL statement_timeout = '10s';

SELECT current_user AS login, ssl, version AS tls_protocol
FROM pg_stat_ssl WHERE pid = pg_backend_pid();

SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
       rolinherit, rolbypassrls, rolreplication
FROM pg_roles WHERE rolname = 'lessa_runtime';

SELECT parent.rolname AS granted_role
FROM pg_auth_members membership
JOIN pg_roles parent ON parent.oid = membership.roleid
JOIN pg_roles member ON member.oid = membership.member
WHERE member.rolname = 'lessa_runtime';

SELECT n.nspname AS schema, pg_get_userbyid(n.nspowner) AS owner,
       has_schema_privilege(runtime.oid, n.oid, 'USAGE') AS runtime_usage,
       has_schema_privilege(runtime.oid, n.oid, 'CREATE') AS runtime_create
FROM pg_namespace n
LEFT JOIN pg_roles runtime ON runtime.rolname = 'lessa_runtime'
WHERE n.nspname IN ('lessa', 'public', 'auth', 'storage')
   OR (n.nspname !~ '^pg_' AND has_schema_privilege(runtime.oid, n.oid, 'CREATE'))
ORDER BY n.nspname;

SELECT c.relname AS relation, pg_get_userbyid(c.relowner) AS owner,
       c.relrowsecurity AS rls, c.relforcerowsecurity AS forced_rls,
       has_table_privilege(runtime.oid, c.oid, 'SELECT') AS runtime_select,
       has_table_privilege(runtime.oid, c.oid, 'INSERT') AS runtime_insert,
       has_table_privilege(runtime.oid, c.oid, 'UPDATE') AS runtime_update,
       has_table_privilege(runtime.oid, c.oid, 'DELETE') AS runtime_delete,
       has_table_privilege(runtime.oid, c.oid, 'TRUNCATE') AS runtime_truncate
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
LEFT JOIN pg_roles runtime ON runtime.rolname = 'lessa_runtime'
WHERE n.nspname = 'lessa' AND c.relkind IN ('r', 'p')
ORDER BY c.relname;

SELECT tablename, policyname, roles, cmd
FROM pg_policies WHERE schemaname = 'lessa'
ORDER BY tablename, policyname;

ROLLBACK;
