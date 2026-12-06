# Authentication and disposable Supabase setup

## Local verification modes

Build the site and Flutter using [Front Door setup](../getting-started.md). Run the following from backend. The launchers disable billable teaching providers. Only `--identity-postgres` uses persistent PostgreSQL.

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
| `DATABASE_URL`, `LESSA_POSTGRES_SCHEMA`, `LESSA_POSTGRES_MIGRATE` | Dedicated backend DSN, private schema (default lessa), and bootstrap/check-only control. Use `LESSA_DB_PATH` for disposable loopback SQLite. [Deployment and TLS](../operations/deployment.md) |
| `LESSA_ALLOWED_ORIGINS` | Align FastAPI CORS with the exact ingress origin. Managed writes and lesson sockets also check the origin directly. |

### Supabase dashboard · email

1. In **Authentication → URL Configuration**, set **Site URL** to `http://127.0.0.1:18765` for the dedicated loopback pilot, with no trailing slash. For a staging project use its actual HTTPS origin. Add `http://127.0.0.1:18765/api/auth/callback/*` to **Redirect URLs** if enabling local Google. For staging allowlist the same path on the exact staging origin. The wildcard matches only the one state segment. Email templates go directly to `/verify/` on Site URL and need no provider callback.
2. In **Authentication → Sign In / Providers → Email**, enable email sign-in and leave **Confirm email** on.
3. In **Authentication → Email Templates**, edit **Confirm signup** and **Reset password**. Use the respective link below as the body link. Disable click tracking or forwarding that rewrites fragments. The browser strips the fragment before posting the hash to `/api/auth/verify`. The learner clicks to verify, which avoids consuming a link merely by browsing it. The reset-only session then uses `/api/auth/reset`.

~~~html
<a href="{{ .SiteURL }}/verify/#token_hash={{ .TokenHash }}&amp;type=email">Confirm your Lessa account</a>
<a href="{{ .SiteURL }}/verify/#token_hash={{ .TokenHash }}&amp;type=recovery">Reset your Lessa password</a>
~~~

4. In **Authentication → SMTP Settings**, enable custom SMTP after approving an existing sender domain. For Resend, verify the sender domain in Resend, configure a From address on it and sender name **Lessa**, set host `smtp.resend.com`, port `465`, username `resend`, and use a sending-limited Resend API key as the SMTP password. Put the key in the dashboard secret field only. Disable tracking for auth messages. Supabase’s built-in mail service targets project team addresses and is limited to two messages per hour. [Custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp) · [Resend SMTP](https://resend.com/changelog/smtp-service)
5. In **Authentication → Rate Limits**, set the project auth-email quota to a pilot-sized limit within the SMTP provider budget, for example 30/hour to start, and retain an appropriate resend cooldown. Verify the actual per-recipient cooldown, OTP lifetime and project limits in the project before testing. [Supabase rate limits](https://supabase.com/docs/guides/auth/rate-limits)
6. Obtain approval for two accessible inboxes. Use Lessa signup and recovery, including **Resend confirmation** at `/resend/`. Confirm pre-verification login is rejected, then open each delivered link. Exercise new, expired, invalid and replayed links, and verify that acknowledgements remain generic. Never save a live email link in test evidence.

### Google Cloud and Supabase · OAuth

1. In **Google Auth Platform → Branding, Audience, and Data Access**, set the consent screen, restrict a test app to approved Google test users, and use only OpenID, email, and profile. In **Clients**, create a **Web application** client. Set the authorized JavaScript origin to the exact Lessa origin, for example `http://127.0.0.1:18765` or the staging HTTPS origin.
2. In **Supabase → Authentication → Sign In / Providers → Google**, copy the platform callback URL. Add that exact URL, normally `https://<project-ref>.supabase.co/auth/v1/callback`, to the Google client's **Authorized redirect URIs**. The Google client redirects to Supabase. Supabase redirects to Lessa using its separate application allowlist from the email setup above.
3. Add the approved Google client ID and secret in Supabase and enable the provider. Set backend `LESSA_GOOGLE_AUTH=true`. The backend validates the state segment in `/api/auth/callback/<state>` against the short-lived HttpOnly flow cookie and exchanges the code with the PKCE verifier. Redact the callback path segment, query, cookies and headers at ingress. The loopback launcher disables HTTP access logs.
4. With an approved Google test user, check cancel, successful sign-in, repeated login preserving the same Lessa ID, the default student role, and wrong-account deletion reauthentication. Lessa maps verified issuer and subject only. Any account linking remains inside Supabase and must depend on verified provider identity. [Supabase Google setup](https://supabase.com/docs/guides/auth/social-sign-in/auth-google) · [PKCE](https://supabase.com/docs/guides/auth/sessions/pkce-flow)

Verify signup, captured verification link, expired and reused links, login, cross-context recovery, reset, logout, refresh/key rotation, Google cancel and accepted login, same-account Google deletion reauthentication and provider deletion. Use two synthetic users and no learner content. Run PostgreSQL migrations and authorization tests against an independently provisioned disposable schema. [Supabase email templates](https://supabase.com/docs/guides/auth/auth-email-templates) · [PKCE](https://supabase.com/docs/guides/auth/sessions/pkce-flow) · [Google Auth](https://supabase.com/docs/guides/auth/social-login/auth-google)

Application sessions last up to eight hours, recovery sessions ten minutes, and Google PKCE cookies five minutes. Secure cookies are derived from an HTTPS origin. `DEMO_MODE=true` does not select a database or disable managed authentication. Managed teaching remains scripted regardless of that flag.

### Lessa application rate limits

Configure `LESSA_AUTH_<BUCKET>_PER_MINUTE` with an integer in 1–1000. Defaults are MAIL 12/IP and MAIL_ACCOUNT 3/recipient (shared by signup, recovery and resend), LOGIN 20/IP and LOGIN_ACCOUNT 8/address, VERIFY 20/IP, RESET 8/IP, GOOGLE 12/IP, CALLBACK 20/IP, DELETE 6/IP and DELETE_ACCOUNT 3/learner, REFRESH 4/session, and LESSON_SOCKET 60/IP. Rejected HTTP attempts return 429 and a 60-second Retry-After. A throttled socket is denied before database access. The local limits supplement provider limits. Use a trusted ingress address configuration and shared rate controls before multi-instance launch.

## Sprint 05 acceptance boundary

A read-only check of the approved development Auth settings showed the email
provider enabled, auto-confirm disabled, and Google disabled. Supabase-generated
test links and the deterministic provider fixture exercise the application
callbacks. They provide no evidence of SMTP delivery or Google consent.
Use the checklist above when an approved sender and inboxes or an approved OAuth
client and test user are available. Do not copy mail payloads, callback links,
provider keys or cookies into evidence.
