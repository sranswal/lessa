# Authentication and disposable Supabase setup

## Local verification modes

Build the site and Flutter using [Front Door setup](FRONT_DOOR.md). Run the following from backend. Each launcher uses a fresh temporary SQLite database and disables billable providers.

| Command | Identity behavior |
| --- | --- |
| `python -m front_door` | Existing isolated seeded demo |
| `python -m front_door --identity-fixture` | Synthetic, in-process GoTrue double, no email or provider traffic |
| `python -m front_door --identity` | Calls the explicitly configured Supabase API, with temporary local learner data |

Enter at [registration](http://127.0.0.1:18765/signup/) or [login](http://127.0.0.1:18765/login/). Account redirects are fixed to Lessa paths. The registered provider URL is server-controlled.

## Real provider configuration

The sprint did not have a Supabase CLI, container runtime, project URL and public key, email capture or SMTP, or an approved Google client. No hosted operations were run. To verify an approved test environment, install or use an existing Supabase CLI and Docker on a disposable machine and run `supabase init` and `supabase start` in a new scratch project. Review ports and keys with `supabase status` without recording them in logs or evidence. A separately approved hosted test project can be substituted. Do not use a production project.

| Variable | Purpose |
| --- | --- |
| `LESSA_MANAGED_AUTH` | Enable managed mode in an independently deployed API. The loopback launcher overrides this according to its argument. |
| `LESSA_AUTH_ORIGIN` | Exact browser origin, without trailing slash. Launcher fixes it to loopback port 18765. Use HTTPS outside loopback. |
| `LESSA_SUPABASE_URL` | Supabase project origin, no auth path or query. |
| `LESSA_SUPABASE_PUBLISHABLE_KEY` | Test project publishable or legacy anon key, read only by FastAPI in this integration. |
| `LESSA_SUPABASE_ADMIN_KEY` | Server-only service-role credential for deleting the corresponding provider user. Validate support for the chosen key format on the disposable instance. No administrative key reaches the browser. |
| `LESSA_SESSION_ENCRYPTION_KEY` | Fernet key supplied through a secret store. Generate one with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` in a private terminal. Revoke stored sessions before changing it. |
| `LESSA_GOOGLE_AUTH` | Set to true only after configuring provider OAuth. Leave false in deterministic CI. |
| `NEON_CONNECTION_STRING`, `LESSA_POSTGRES_SCHEMA` | Existing PostgreSQL adapter settings for a new dedicated learner environment. Verify TLS and backups. `LESSA_DB_PATH` takes precedence for disposable SQLite and is restricted to a loopback origin in managed mode. |
| `LESSA_ALLOWED_ORIGINS` | Align FastAPI CORS with the exact ingress origin. Managed writes and lesson sockets also check the origin directly. |

Set the provider site URL to the app origin. Enable email confirmations. Configure these templates using Supabase’s token hash field. The token is sent in a fragment, stripped by the browser UI before verification, and submitted in the body of a same-origin POST. The URL contains no access or refresh token.

- Confirm signup link: `http://127.0.0.1:18765/verify/#token_hash={{ .TokenHash }}&type=email`
- Recovery link: `http://127.0.0.1:18765/verify/#token_hash={{ .TokenHash }}&type=recovery`

For Google, create or select a separately approved OAuth client. Google’s authorized redirect URI is the exact GoTrue callback displayed by the provider, normally the Supabase origin plus `/auth/v1/callback`. Configure the Google client ID and secret in Supabase. Supabase’s **application** redirect allowlist includes `http://127.0.0.1:18765/api/auth/callback` for local testing. Repeat with exact HTTPS URLs for staging. Set `LESSA_GOOGLE_AUTH=true` after configuration. FastAPI holds the PKCE verifier in a short-lived HttpOnly cookie. Redact query strings on callback access logs and disable credential/header capture. The loopback launcher disables access logs.

Verify signup, captured verification link, expired and reused links, login, cross-context recovery, reset, logout, refresh/key rotation, Google cancel and accepted login, same-account Google deletion reauthentication and provider deletion. Use two synthetic users and no learner content. Run PostgreSQL migrations and authorization tests against an independently provisioned disposable schema. [Supabase email templates](https://supabase.com/docs/guides/auth/auth-email-templates) · [PKCE](https://supabase.com/docs/guides/auth/sessions/pkce-flow) · [Google Auth](https://supabase.com/docs/guides/auth/social-login/auth-google)
