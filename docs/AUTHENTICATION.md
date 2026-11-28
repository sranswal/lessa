# Authentication and disposable Supabase setup

## Local verification modes

Build the site and Flutter using [Front Door setup](FRONT_DOOR.md). Run the following from backend. Each launcher uses a fresh temporary SQLite database and disables billable providers.

| Command | Identity behavior |
| --- | --- |
| `python -m front_door` | Existing isolated seeded demo |
| `python -m front_door --identity-fixture` | Synthetic, in-process GoTrue double, no email or provider traffic |
| `python -m front_door --identity` | Calls the explicitly configured Supabase API, with temporary local learner data |
| `python -m front_door --identity-postgres` | Real Supabase Auth and the dedicated Supabase PostgreSQL application schema |

Enter at [registration](http://127.0.0.1:18765/signup/) or [login](http://127.0.0.1:18765/login/). Account redirects are fixed to Lessa paths. The registered provider URL is server-controlled.

## Real provider configuration

Sprint 02.1 verified the approved dedicated Supabase project with two synthetic aliases and provider-generated confirmation and recovery links. It did not send email. SMTP delivery and Google OAuth require separate verification. For a local disposable project, use Supabase CLI and Docker in a scratch directory and select an asymmetric signing key. Never copy credential values into logs or evidence. Do not use production credentials for tests.

| Variable | Purpose |
| --- | --- |
| `LESSA_MANAGED_AUTH` | Enable managed mode in an independently deployed API. The loopback launcher overrides this according to its argument. |
| `LESSA_AUTH_ORIGIN` | Exact browser origin, without trailing slash. Launcher fixes it to loopback port 18765. Use HTTPS outside loopback. |
| `SUPABASE_URL` | Supabase project origin. JWT issuer is this origin plus /auth/v1. Audience is authenticated. |
| `SUPABASE_PUBLISHABLE_KEY` | Project publishable or legacy anon key, used by FastAPI in this integration. |
| `SUPABASE_SECRET_KEY` | Server-only secret key for admin deletion. Legacy service-role JWTs are also accepted by the adapter. |
| `SUPABASE_JWKS_URL` | Optional explicit, canonical /auth/v1/.well-known/jwks.json under the same project origin. Asymmetric ES256 or RS256 is required. |
| `LESSA_SESSION_ENCRYPTION_KEY` | Fernet key supplied through a secret store. Generate one with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` in a private terminal. Revoke stored sessions before changing it. |
| `LESSA_GOOGLE_AUTH` | Set to true only after configuring provider OAuth. Leave false in deterministic CI. |
| `DATABASE_URL`, `LESSA_POSTGRES_SCHEMA`, `LESSA_POSTGRES_MIGRATE` | Dedicated backend DSN, private schema (default lessa), and bootstrap/check-only control. Use `LESSA_DB_PATH` for disposable loopback SQLite. [Deployment and TLS](../DEPLOYMENT.md) |
| `LESSA_ALLOWED_ORIGINS` | Align FastAPI CORS with the exact ingress origin. Managed writes and lesson sockets also check the origin directly. |

Set the provider site URL to the app origin. Enable email confirmations. Configure these templates using Supabase’s token hash field. The token is sent in a fragment, stripped by the browser UI before verification, and submitted in the body of a same-origin POST. The URL contains no access or refresh token.

In the Supabase dashboard, open **Authentication → URL Configuration** to set the site URL and exact callback allowlist, then **Authentication → Email Templates** to update Confirm signup and Reset password. In **Authentication → SMTP Settings**, configure an approved SMTP service and verified sender. Supabase's default mail service only sends to authorized addresses and is unsuitable for broad signup. Test with two approved working inboxes. [Custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp)

- Confirm signup link: `http://127.0.0.1:18765/verify/#token_hash={{ .TokenHash }}&type=email`
- Recovery link: `http://127.0.0.1:18765/verify/#token_hash={{ .TokenHash }}&type=recovery`

For Google, create or select a separately approved OAuth client. Google’s authorized redirect URI is the exact GoTrue callback displayed by the provider, normally the Supabase origin plus `/auth/v1/callback`. Configure the Google client ID and secret in Supabase. Supabase’s **application** redirect allowlist includes `http://127.0.0.1:18765/api/auth/callback` for local testing. Repeat with exact HTTPS URLs for staging. Set `LESSA_GOOGLE_AUTH=true` after configuration. FastAPI holds the PKCE verifier in a short-lived HttpOnly cookie. Redact query strings on callback access logs and disable credential/header capture. The loopback launcher disables access logs.

Verify signup, captured verification link, expired and reused links, login, cross-context recovery, reset, logout, refresh/key rotation, Google cancel and accepted login, same-account Google deletion reauthentication and provider deletion. Use two synthetic users and no learner content. Run PostgreSQL migrations and authorization tests against an independently provisioned disposable schema. [Supabase email templates](https://supabase.com/docs/guides/auth/auth-email-templates) · [PKCE](https://supabase.com/docs/guides/auth/sessions/pkce-flow) · [Google Auth](https://supabase.com/docs/guides/auth/social-login/auth-google)

Application sessions last up to eight hours, recovery sessions ten minutes, and Google PKCE cookies five minutes. Secure cookies are derived from an HTTPS origin. `DEMO_MODE=true` does not select a database or disable managed authentication. Managed teaching remains scripted regardless of that flag.
