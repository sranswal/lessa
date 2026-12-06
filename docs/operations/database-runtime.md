# Restricted PostgreSQL runtime

Use the dedicated project with the already initialized private `lessa` schema. Keep the schema out of the Supabase Data API exposed-schema list. Keep the database owner connection in migration tooling only.

## Certificate and role setup

Use [the read-only preflight](../runtime_preflight.sql) before any hosted mutation.
Connect using an approved owner service with verify-full and the dashboard CA.
Run `psql -X -v ON_ERROR_STOP=1 -f docs/runtime_preflight.sql` using protected
libpq service and password files. Check current TLS, application object ownership,
RLS, and whether the candidate role already exists. Check the dashboard separately
for Data API schema exposure. Use the same read-only probe with the candidate
login afterward. Review effective schema grants inherited via PUBLIC as well as
direct grants. Treat permanent CREATE in any schema, unexpected memberships,
ownership, bypass rights, application marker writes or browser privileges as
acceptance failures and stop for separate review. Review any readable or writable
non-application relations, executable application or managed routines, and
unexpected CONNECT or TEMP rights under project defaults. The credential column
list should contain only student_id and digest.

1. Open **Supabase Dashboard → Database Settings → SSL Configuration → Download certificate** for this project. Store the public CA file in a deployment trust bundle or outside the checkout. Keep the direct endpoint currently configured. Use its hostname in the connection string.
2. Add `sslmode=verify-full` and `sslrootcert=<absolute path to project CA>` to the owner connection. Use an appropriately escaped URI or libpq keyword DSN. With this DSN, verify `SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()` returns true. Also test failure with the wrong CA. Do not upload or print the DSN.
3. Review [runtime_role.sql](../../backend/runtime_role.sql). With the verified owner connection supplied via protected libpq configuration, run `psql --single-transaction --set=ON_ERROR_STOP=1 --file=backend/runtime_role.sql` from the repository root. The SQL deliberately fails if the name is already in use. It creates a NOLOGIN role and uses explicit table and identity-sequence grants. It does not grant Supabase schema privileges or change any browser role.
4. In the same owner administration environment use psql `\password lessa_runtime` to set a generated unique password without including it in the command. Confirm SCRAM password encryption. Enable the role via `ALTER ROLE lessa_runtime LOGIN;`. Put the runtime DSN in the backend secret store as `DATABASE_URL`. Keep the original host, database and verified CA parameters, and use `lessa_runtime` as the login. Do not set an owner fallback.
5. Start FastAPI with `LESSA_POSTGRES_MIGRATE=false` and `LESSA_POSTGRES_REQUIRE_VERIFY_FULL=true`. Verify startup, rollback, new-class persistence after restart, destruction of disposable test accounts, and both learners' access boundaries. Confirm the runtime cannot create tables, modify catalog and migration markers, or change roles. Confirm the anonymous and authenticated Data API requests still fail for `lessa`.

## Migrations and pooling

Run schema changes once with a separately injected owner DSN and `LESSA_POSTGRES_MIGRATE=true`. Review every table and sequence added by a migration before extending runtime grants or RLS policies. Runtime role RLS permits its approved table operations. FastAPI remains responsible for per-learner ownership. Never grant the runtime policies to Data API roles.

Keep the current direct connection and existing per-process psycopg pool of one to five connections. Before scaling, budget the total database connections across workers and migrations. Use the Supabase session pooler on IPv4-only hosts if required and test its certificate and role-specific username independently. Stateful WebSockets and the in-memory authorization limiters still need multi-instance coordination. No pooler mode was changed here. [Supabase TLS](https://supabase.com/docs/guides/platform/ssl-enforcement)

## Staging acceptance

Use a single approved HTTPS origin. Serve the Next.js export and Flutter bundle from
that origin, and proxy /api and /ws to one FastAPI worker initially. Forward WebSocket
upgrades over WSS and preserve the canonical host. Configure LESSA_AUTH_ORIGIN and
LESSA_ALLOWED_ORIGINS to the exact HTTPS origin. Verify cookie flags, onboarding and
private route redirects from an unauthenticated browser. Redact cookie headers, callback
paths, and lesson query strings from ingress logs.

Use a dedicated Supabase Auth project and private PostgreSQL schema for synthetic
learners. Use the owner connection only in the migration step. Start the application
with LESSA_POSTGRES_MIGRATE=false and LESSA_POSTGRES_REQUIRE_VERIFY_FULL=true. Use the
project CA and database hostname as verified local files and configuration, then
confirm that both a wrong CA and a wrong hostname fail. Run the existing gated
Supabase test with the runtime DSN and encrypted session key. Confirm allowed reads and
learner writes, then check lack of schema creation, catalog and migration writes,
role administration, and browser Data API access. Run verification before inviting
anyone. Keep migration and runtime credentials distinct and avoid using an owner
credential as an application fallback.

Start with the existing eight-hour browser session and process-local authentication
rate limits. Size ingress and connection budgets using observed load on the single
worker and the one-to-five PostgreSQL connection pool. Test socket cleanup, proxy
timeouts, restart and logout before raising limits or adding workers. Keep the public
preview provider-free and the managed app scripted. Delivered email, Google OAuth,
verified runtime TLS, restricted runtime login and approved provider/privacy
arrangements remain independent release checks. No staging resource was provisioned
for this plan.

## Sprint 05 proposed hosted change

For approval, review the complete statements in [runtime_role.sql](../../backend/runtime_role.sql).
The proposal creates one capability-limited NOLOGIN role, grants usage only on the
application schema, then grants catalog and migration-marker SELECT, narrowly scoped
learner-table reads and writes, and USAGE on five application identity sequences.
It installs policies for that role alone. The operator would set a random password
through the secret workflow, enable LOGIN, and bind it to the pilot secret store.
It does not change table ownership or grants to existing roles. Sprint 05 exercised
these exact statements in disposable PostgreSQL with a separately authenticated login.
No hosted role or grant was changed.

In the approved Supabase project, go to **Database → Settings → SSL Configuration →
Download Certificate**. Store that public CA bundle at a read-only absolute path in
the worker, outside Git. Copy the exact direct host from **Connect** into the DSN.
Use `sslmode=verify-full sslrootcert=/absolute/path/to/downloaded-ca.crt`.
Run a read-only connection with the real hostname first, then verify that an unrelated
CA and an intentionally mismatched hostname fail. An IPv4-only host can be evaluated
with the **Session pooler** URL at port 5432 and its project-qualified username.
Preserve both certificate checks with its own dashboard-supplied hostname.

### Exact hosted approval scope

Approve the committed runtime_role.sql as a single owner transaction, followed
by `\\password lessa_runtime` over the verified owner connection and
`ALTER ROLE lessa_runtime LOGIN;`. Keep the runtime DSN in a separate candidate
secret until the login and TLS checks pass. Approve `ALTER ROLE lessa_runtime NOLOGIN;`
as the rollback of new logins and stop the candidate worker if acceptance fails.
Existing connections must be drained by stopping the worker. Review any further
cleanup separately. Keep the current application credentials in place throughout
preflight. Any schema repair or Supabase-managed privilege change requires its own
review and approval.

To prove hostname validation, repeat the verify-full connect with a fresh resolved
address supplied as libpq hostaddr and a nonmatching hostname supplied as host.
Use the same endpoint, user and trusted CA. Require a certificate name error,
not a DNS or routing failure. For trust validation use a valid unrelated CA file
with the correct hostname and require a certificate verification failure. Record
only outcomes and sanitized error categories. Retest the correct configuration
before the acceptance worker starts.
