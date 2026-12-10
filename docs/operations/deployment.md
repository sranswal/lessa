# Lessa infrastructure and deployment

The current architecture uses a static Next.js site and Flutter Web, FastAPI for the shared authentication/session and WebSocket boundary, Supabase Auth, and Supabase PostgreSQL in a private application schema. Supabase Storage is an approved future option. No buckets or file-storage integrations are provisioned in this sprint. SQLite is for isolated local development and tests. Existing Gemini Live and LiveAvatar integrations stay available in authorized development. The local launchers and managed account pilot use deterministic teaching.

```mermaid
flowchart LR
    Browser["Next.js public site and Flutter Web"] -->|"Same-origin session and WSS"| API["FastAPI"]
    API -->|"Verified identity and JWKS"| Auth["Supabase Auth"]
    API -->|"Private lessa schema"| DB["Supabase PostgreSQL"]
    API -. "Isolated tests" .-> SQLite["SQLite"]
    API -. "Future files" .-> Storage["Supabase Storage"]
```

## Render native Python service

For hosted Gemini and LiveAvatar with managed accounts, use the separate
[live Render deployment](render-live.md). The instructions below retain the scripted pilot.

Use branch `main`, leave **Root Directory** empty, and set `PYTHON_VERSION=3.12.16`
and `NODE_VERSION=24.21.0`. Set **Build Command** to:

```sh
bash scripts/render-build.sh
```

The [tracked build script](../../scripts/render-build.sh) installs Python dependencies,
checks Uvicorn, and builds Next.js and Flutter with same-origin WebSockets. It stops
on failures and verifies both frontend entry points. Do not paste a multiline
script into a field that flattens newlines: `set -eu python ...` only sets shell
arguments and can falsely succeed without installing anything.

Set **Start Command** to this single line and **Health Check Path** to `/health`:

```sh
python -m uvicorn --app-dir backend pilot:application --factory --host 0.0.0.0 --port "$PORT" --workers 1 --no-access-log --ws-max-size 1048576 --ws-max-queue 16 --timeout-keep-alive 5 --timeout-graceful-shutdown 15
```

Configure the exact HTTPS `LESSA_AUTH_ORIGIN`, Supabase Auth credentials and a
persistent `LESSA_SESSION_ENCRYPTION_KEY` through Render's environment settings.
The pilot requires the initialized private schema, restricted runtime database
login and verified TLS described below; use an absolute CA secret-file path
such as `/etc/secrets/supabase-ca.crt` in the DSN. Keep migrations disabled and
omit SQLite and teaching-provider keys. Never commit the environment file.

### Teaching-provider credential startup error

`pilot:application` is the managed, scripted deployment. It rejects nonempty
`GEMINI_API_KEY` and `LIVEAVATAR_API_KEY` before importing the application.
Remove both credentials from this service's Environment settings. If credentials
are inherited from a shared environment group, isolate this pilot's configuration
without removing credentials needed by other services. A service-level empty
value can override an inherited credential; empty values are accepted by the
pilot. Preserve the Supabase, database, session-encryption and origin settings.
Apply the change with a deploy, then verify `/health` and startup logs.
See [Render environment configuration](https://render.com/docs/configure-environment-variables).

Setting `DEMO_MODE=false` does not enable live teaching through this launcher:
it forces scripted mode, managed authentication, verified database TLS and
disabled legacy WebSockets. Do not remove the credential guard or switch to
`app.main:app` to bypass this error. To enable hosted Gemini and LiveAvatar,
use the explicit [live deployment launcher](render-live.md), which preserves
the managed authentication and database boundary.

After updating commands, deploy the latest commit to rebuild the application;
restarting an old artifact does not install missing dependencies. Verify health,
static pages, account callbacks and authenticated classroom WebSockets before
sharing the deployment.

## Local start

Build Next.js and Flutter using the [Front Door guide](../getting-started.md). From backend, use the configured Python environment:

~~~powershell
.\.venv\Scripts\python.exe -m front_door --identity-postgres
~~~

Open [Lessa](http://127.0.0.1:18765/), [login](http://127.0.0.1:18765/login/), or [Flutter](http://127.0.0.1:18765/app/). This mode uses Supabase Auth and the dedicated PostgreSQL database, binds to loopback, and forcibly disables Gemini, LiveAvatar and demo accounts. With no flag the launcher uses fresh SQLite and the seeded demo. With `--identity-fixture` it uses fresh SQLite and a signed local identity double. With `--identity` it uses real Supabase Auth and fresh SQLite. Keep experiment data synthetic.

## Configuration and connection strategy

Process variables override the selected dotenv file. The loader chooses `backend/.env` when present and otherwise the repository-root `.env`. Keep both ignored. `DATABASE_URL` is the only PostgreSQL DSN. `LESSA_DB_PATH` explicitly selects SQLite. Failure to reach PostgreSQL fails startup rather than selecting another database. Managed mode requires a DSN or explicit loopback SQLite.

The Render startup logs confirmed that the configured Supabase Direct connection resolves over IPv6 and fails with `Network is unreachable`. Use the **Session pooler** for this IPv4 deployment, following the [verified pooler cutover procedure](database-runtime.md#render-session-pooler-cutover). Copy the actual endpoint from the project's **Connect** dialog; never construct a pooler hostname from the region. Use the project-qualified restricted runtime username and port **5432**, not the owner username or transaction-pooler port 6543. psycopg continues to disable automatic prepared statements and reset the transaction-local search path each checkout. Keep the migration credential separate. [Supabase connection modes](https://supabase.com/docs/guides/database/connecting-to-postgres)

The DSN can configure `sslmode=verify-full` and `sslrootcert`. Download the project root certificate from Supabase’s database SSL configuration and test verification before staging. The current connection negotiated TLS in `require` mode. The system-root verify-full probe did not succeed. Do not disable TLS for a remote DSN. Only explicit loopback development can use `sslmode=disable`. [Supabase SSL configuration](https://supabase.com/docs/guides/platform/ssl-enforcement)

## Private schema and migrations

The [runtime role runbook](database-runtime.md) contains the reviewed least-privilege grants, dashboard CA instructions and separate login and migration steps. The role was tested in a rollback-only transaction. A provisioned login over verified TLS remains an acceptance gate.

Set `LESSA_POSTGRES_SCHEMA=lessa` and keep that schema out of the dashboard’s Data API exposed-schema list. Bootstrap only after inspecting the dedicated database and approving application DDL. The workspace initialization adds current schema objects, applies the identity migration, revokes frontend schema/table/sequence/function access, enables policy-free RLS on its tables, and records the privacy migration version. It operates on the application schema. Supabase-owned auth, storage and public schemas are outside its scope. The RLS posture blocks non-owner access unless explicitly granted; FastAPI checks each learner’s ownership.

Use `LESSA_POSTGRES_MIGRATE=true` only for approved bootstrap with an owner credential. Use `LESSA_POSTGRES_MIGRATE=false` for ordinary startup after bootstrap. Startup then checks the schema versions without DDL. The dedicated acceptance connection uses the project’s existing owner credential. Before production, provision a separate backend-only login with no create-role, create-database, owner, or bypass-RLS privilege. Grant only schema usage, the necessary application DML and sequence privileges, catalog and marker reads, and RLS policies scoped explicitly to that backend role. Do not grant those policies to browser roles. Validate owner migrations and the restricted runtime independently. Keep privilege setup and backup restore inside the agreed operational process.

The legacy [SQLite snapshot importer](../../backend/app/migrate_sqlite.py) targets an explicitly selected empty PostgreSQL destination and cannot import managed identity databases. No old Neon data was copied. Preserve the previous database and backups until data provenance and any preservation need are decided. The earlier dual-provider architecture stays in Git and the discovery records. Consolidation reduces the number of separate infrastructure products and retains FastAPI as the authorization boundary.

## Staging gates

Use a single HTTPS origin for static pages, Flutter under /app/, FastAPI under /api/ and WebSockets under /ws/. Restrict trusted proxy handling and origins, redact auth headers, cookies and callback query strings, and keep one worker until active lesson and deletion coordination is durable. Verify sustained WSS, rollback, backup/deletion replay, application quotas, and a project certificate. Apply the [identity setup](../guides/authentication.md) and [user privacy gates](../archive/discovery/security-and-privacy-plan.md) before enabling account or audience access. No production deployment or infrastructure provisioning is authorized by this guide.

## Sprint 05 candidate

The staged worker uses the same static routing as the local preview. Serve
the [ingress template](../../deploy/nginx-pilot.conf) from an approved HTTPS host.
The worker binds to loopback on port 18765 and trusts forwarded addresses
only from loopback. Configure and run nginx syntax and WSS checks on the
selected host. Keep the worker private, strip client-supplied forwarded
headers and keep request paths and cookies out of access logs. The included
limits are initial pilot defaults. Validate them against approved traffic and
monitor retry behavior. Keep one worker for in-memory lesson and rate accounting.

From the candidate commit, build the locked website and Flutter bundles with the
[Front Door instructions](../getting-started.md). For the release build replace the
Flutter WebSocket define with `--dart-define=LESSA_WS_URL=same-origin`.
Run `python scripts/package_pilot.py <output-dir>/lessa-pilot.zip` from a clean
tracked worktree. The archive contains the built frontends, committed runtime
sources, runtime role SQL and a per-file manifest bound to the Git SHA. Verify
the companion SHA-256 before unpacking. Create a Python environment, install
`backend/requirements.txt`, inject only the approved staging environment
variables, then start `python -m pilot` from the extracted backend directory.
The archive does not include installed dependencies or deployment secrets.

Before starting, set LESSA_AUTH_ORIGIN to the exact HTTPS origin and configure
the dedicated SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY and
LESSA_SESSION_ENCRYPTION_KEY through the backend secret store. The pilot worker
requires the separate `lessa_runtime` DSN with a database hostname, verify-full,
and an absolute CA filename. It binds the Host and browser origin, disables
migrations, and refuses teaching-provider keys and SQLite. Stage and inspect
logs with synthetic accounts. Confirm health, static refresh, wrong Host
denial, Secure HttpOnly cookies, cross-origin write denial, authenticated
WSS and a graceful shutdown before enabling account entry. Roll back by
restoring the previous verified archive and worker configuration. Review database
compatibility separately before any schema migration.

Use the [Sprint 06 staging rehearsal](staging.md) to configure
tester access, rehearse the HTTPS/WSS topology and record hosted acceptance.
