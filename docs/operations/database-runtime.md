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

Keep the existing per-process psycopg pool of one to five connections. For Render's IPv4 network, use the Session Pooler cutover below; the direct connection remains suitable for a separately authorized migration environment with compatible networking. Before scaling, budget the total database connections across workers and migrations. Stateful WebSockets and the in-memory authorization limiters still need multi-instance coordination. [Supabase TLS](https://supabase.com/docs/guides/platform/ssl-enforcement)

## Render Session Pooler cutover

For project `njqyhzarvbhnkyxwqelx`, the dashboard-confirmed Session Pooler is
`aws-1-ap-southeast-1.pooler.supabase.com:5432`, database `postgres`. Local checks
on 9 December 2026 verified IPv4 connectivity and `sslmode=verify-full` with the
downloaded `supabase-ca.crt`. Both an unrelated CA and a mismatched hostname were
rejected by certificate validation; the correct connection passed again afterward.

The prior Render username was `postgres`; the restricted role did not exist.
With explicit owner approval, `backend/runtime_role.sql` was applied and a newly
generated SCRAM password set for `lessa_runtime`, with LOGIN enabled. A separate
connection as `lessa_runtime.njqyhzarvbhnkyxwqelx` passed the runtime preflight.
Its effective PostgreSQL identity is `lessa_runtime`, without elevated role flags,
schema CREATE or migration-marker INSERT. The private and identity schema markers
are version 1, all 29 application tables have RLS, and browser roles still lack
private-schema USAGE. These checks do not claim exhaustive grant or browser testing.

The candidate DSNs are stored outside Git in an owner-protected local file;
credentials are never included in this runbook. Render cutover was verified on
9 December 2026: deploy `dep-dccdlap42hec73d2its0` became live after both teaching
provider values were cleared. Application startup completed; `/health` returned
200 with PostgreSQL storage and scripted mode, and `/` and `/app/` returned 200.
Authenticated learner journeys and live WSS were not exercised by this smoke check.

1. Open that project in Supabase, choose **Connect → Session pooler**, and record
   the exact hostname, database and port (5432). Do not infer the hostname from
   the region or substitute the transaction pooler (6543).
2. Use `lessa_runtime.njqyhzarvbhnkyxwqelx` as the pooler routing username and the
   approved **lessa_runtime** password. The effective PostgreSQL role must still
   be `lessa_runtime`; do not use the dashboard's default `postgres` credential,
   reset passwords, or create roles as part of this network change.
3. Verify the trust bundle for the actual pooler endpoint. Keep `sslmode=verify-full`
   and an absolute, readable `sslrootcert` path. Do not assume that a certificate
   downloaded for the direct database endpoint also trusts the pooler. Obtain
   the appropriate CA chain from the provider if verification fails; never fall
   back to `require` or disable hostname checks.
4. In a protected local process, set `LESSA_SESSION_POOLER_URL` to the candidate
   DSN with the **local** absolute CA path and set `LESSA_SUPABASE_PROJECT_REF` to
   `njqyhzarvbhnkyxwqelx`. From `backend`, run `python -m preflight_pooler` using
   the backend environment. The command does not load `.env`, print the DSN,
   run migrations, or write application data. It verifies TLS on the client-to-pooler
   connection and reuses the application's restricted-role and schema-marker checks
   in a read-only transaction. This is not a complete audit of all database grants.
5. Perform the wrong-CA and wrong-hostname negative checks described below with
   that same endpoint and credential, then repeat the successful preflight. A
   network failure does not prove certificate rejection. Keep credentials out of
   shell history and test output.
6. Update only Render's `DATABASE_URL` with the verified candidate, replacing the
   local CA path with the deployed secret-file path. If the existing trust file
   does not contain the verified pooler CA, upload the verified public CA bundle
   as a Render secret file first. Preserve other services and environment groups.

The required Render configuration is:

| Setting | Required value |
| --- | --- |
| `DATABASE_URL` | Verified Session Pooler DSN as described below |
| `LESSA_POSTGRES_REQUIRE_VERIFY_FULL` | `true` (also forced by the pilot) |
| `LESSA_POSTGRES_RUNTIME_ROLE` | `lessa_runtime` (forced by the pilot) |
| `LESSA_POSTGRES_MIGRATE` | `false` |
| `LESSA_POSTGRES_SCHEMA` | `lessa` |
| `LESSA_DB_PATH` | Absent |
| `GEMINI_API_KEY`, `LIVEAVATAR_API_KEY` | Absent or empty |

Verified endpoint configuration below; substitute only the approved runtime
password through the protected secret workflow, never a `postgres` password:

```text
host=aws-1-ap-southeast-1.pooler.supabase.com port=5432 dbname=postgres user=lessa_runtime.njqyhzarvbhnkyxwqelx password=<runtime-password> sslmode=verify-full sslrootcert=/etc/secrets/supabase-ca.crt gssencmode=disable connect_timeout=12
```

Use `psycopg.conninfo.make_conninfo` or correct URI percent-encoding when building
the secret value; passwords may contain spaces, quotes or reserved characters.
Preserve Supabase Auth, session encryption, canonical origin, scripted mode and
legacy-WebSocket restrictions. The two `LESSA_SESSION_POOLER_URL` and
`LESSA_SUPABASE_PROJECT_REF` inputs are local preflight inputs, not new runtime
settings. The application still reads only `DATABASE_URL`.

Save and deploy the corrected environment with the existing build/start commands.
Do not merely restart an older deployment. Wait for Render to report `live`, then
verify `/health`, `/`, `/app/`, managed authentication and authenticated WSS.
Check startup logs for connection, TLS, role or schema failures. Preserve the
previous secret in an approved secret store for rollback; note that restoring
the direct IPv6 endpoint will also restore the known network failure.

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
