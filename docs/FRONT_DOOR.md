# Lessa Front Door

This sprint adds the public website and a local single-origin feasibility server. The inspected application baseline is `62f92ee`. The discovery documentation was checkpointed separately at `fc31884`.

## Start locally

Use Git, Node 24, Python 3.12, Flutter 3.47.5 (Dart >=3.12), and Chrome/Chromium.
Clone the approved repository and check out the release commit, or extract the
verified source ZIP; then run from its root. No sibling files, dotenv file,
Supabase project or teaching-provider key is needed. First installation downloads
dependencies. npm and Flutter dependencies use committed lockfiles; Python uses
the declared ranges in `backend/requirements.txt`, so a future environment is not
claimed to be byte-identical. PowerShell:

~~~powershell
$env:NEXT_TELEMETRY_DISABLED='1'
npm.cmd --prefix web ci
npm.cmd --prefix web run build
Push-Location flutter_client
flutter pub get --enforce-lockfile
flutter build web --no-pub --base-href /app/ --no-web-resources-cdn --dart-define=LESSA_WS_URL=same-origin
Pop-Location
Push-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m front_door
Pop-Location
~~~

An existing working backend virtual environment may be reused. On Linux use npm and `.venv/bin/python`. Open [the local site](http://127.0.0.1:18765/) or [the Flutter app](http://127.0.0.1:18765/app/). Local synthetic sign-in uses `ananya.sharma@lessa.demo` and `local-synthetic-only`. That fixture password belongs to the loopback launcher. Each server start uses a new temporary SQLite database, ignores dotenv and existing databases, disables Gemini and LiveAvatar credentials, and keeps legacy anonymous sockets and teacher seeding off. The temporary database is removed on graceful shutdown. Use synthetic data only.

Linux/macOS equivalent, from the root:

```sh
export NEXT_TELEMETRY_DISABLED=1
npm --prefix web ci
npm --prefix web run build
(cd flutter_client && flutter pub get --enforce-lockfile && flutter build web --no-pub --base-href /app/ --no-web-resources-cdn --dart-define=LESSA_WS_URL=same-origin)
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
(cd backend && .venv/bin/python -m front_door)
```

Port 18765 must be free; do not terminate an unrelated server. Refresh the browser
to test persistence within this running fixture; restarting the launcher creates
a fresh database. Follow the [judge walkthrough](../DEMO.md#current-provider-free-judge-walkthrough).
The identity fixture additionally needs the committed `backend/tests/identity_fixture.py`;
use the complete source release for it, not the restricted pilot runtime ZIP.

For tests, install Chromium with `cd web && npx playwright install chromium`.
Run backend pytest from `backend`, then `python scripts/test_flutter_components.py`
from the root. The component harness avoids the native SoLoud build hook; full
native audio tests still need the platform C++ toolchain. Browser checks and their
fixture modes are defined in `.github/workflows/front-door.yml`; recovery supports
`LESSA_TEST_PYTHON` to select the installed Python interpreter on any platform.

The public classroom preview is interactive and silent. It does not require sign-in, API calls, sockets, microphone, or a provider. Optional narration and a dark theme were deferred. To exercise the existing classroom, start a scripted Mathematics lesson from the signed-in app.

## Routing and ingress

| Boundary | Local behavior | Future production check |
| --- | --- | --- |
| Public routes | Next static export with trailing-slash pages. No Node runtime at the origin. | Configure approved canonical origin and sitemap, approved legal copy, caching, and private-page indexing policy. |
| /app/ | Flutter uses the /app/ base and an explicit local WS URL. Missing assets return 404. Extensionless paths receive the existing Flutter shell. | Verify client deep-link intent, asset cache and service-worker scope. Serving the shell does not add new Flutter routes. |
| /api/ and /ws/ | Direct to existing FastAPI on the same origin. | Require TLS/WSS, exact origin checks, per-route caching, no authentication headers in logs, sustained sockets, timeouts and drain. Keep one worker until active runs use shared coordination. |
| Auth callbacks | Log in and Start learning explain availability and link to the existing synthetic classroom. They collect no credentials. | Implement backend callback under the app origin, enforce state/PKCE and exact redirects and preserve only safe return paths. |
| Browser policy | Public pages suppress microphone, camera and geolocation and deny framing. Flutter needs a secure context for microphone access. | Review independent CSP policies. Hash framework inline scripts for static pages and test Flutter CanvasKit/Wasm and optional LiveKit separately. The local server does not establish production CSP or physical microphone acceptance. |

## Identity spike handoff

This section records the Front Door spike's original blocker. For the current consolidated configuration, real-provider acceptance, and loopback launch flags, see the [Supabase setup](AUTHENTICATION.md) and [Sprint 02.1 evidence](SUPABASE_CONSOLIDATION.md).

Supabase CLI, a local container runtime, disposable project configuration and an approved hosted identity project were unavailable. Account creation, verification, Google sign-in, recovery, token validation, expiry and revocation, identity mapping, and independent two-learner REST and WebSocket isolation therefore remain blocked. Existing synthetic account checks use the legacy demo path. No provider account, OAuth client or email service was created.

1. With approval, install the reviewed Supabase CLI and Docker, run `supabase init` and `supabase start` in a disposable directory, then use the API and mail catcher printed by `supabase status`. Do not copy credential output into Git or evidence. Use a fresh scratch database for Lessa.
2. Configure the exact Lessa origin and allowed application callback at /api/auth/callback in the disposable Auth settings. Enable confirmation and exercise sign-up, expiry, replay and password recovery for two synthetic inboxes through the captured mail interface.
3. Use an explicitly approved Google OAuth client. Register the Supabase Auth provider callback with Google, typically its API base plus /auth/v1/callback. Verify the exact callback for the installed configuration. Supply credentials through environment references and separately allowlist the Lessa return callback in Supabase. Test provider cancellation and retry before assessing success.
4. Before enabling public entry, implement a server-managed PKCE callback and validate expected token signature, issuer, audience, expiry and subject using issuer metadata or an approved server verifier. Map issuer plus subject to a stable local learner ID in a transaction. Issue an opaque host-only session and a short-lived single-use lesson ticket. Retain existing demo authentication in a separate environment.
5. Verify two unrelated learners cannot access each other’s threads, board, assessments, or lesson sockets. Check rejection of wrong origin, expired or reused tickets, and revocation before and after connection. Use Firebase as fallback if Supabase cannot meet the acceptance gates. [Supabase local development](https://supabase.com/docs/guides/local-development) · [Google provider setup](https://supabase.com/docs/guides/auth/social-login/auth-google)

## Provider boundary and release guardrails

Gemini is coupled to session opening, streaming, audio, and tool responses in `backend/app/main.py`. Studio and assessment question generation have separate calls. Preserve board and teaching schemas. Introduce a narrow provider interface for session creation, normalized streams, tool results, close and cancellation, then verify a deterministic implementation before testing another provider. Evaluate Vertex AI Live or another realtime provider against its own audience eligibility, privacy terms, data retention, tool semantics, languages, audio formats, interruption, latency, region, and budget. The current Gemini Developer API restriction on clients directed to or likely used by people under 18 is a release blocker for the intended audience. The public preview remains independent of this decision. [Gemini API terms](https://aistudio.google.com/docs/terms#age-requirements)

## Dependency and asset review

Next.js, React, React DOM, Tailwind, the Tailwind PostCSS plugin and the type declaration packages use MIT. TypeScript and Playwright use Apache-2.0. The npm lockfile records versions and integrity data. Keep transitive notices for any release. The web-sized logo and icon derive from the original tracked Flutter brand assets using lossless layout preservation, resizing and web-appropriate compression. The Jakarta font is self-hosted and its existing OFL notice is copied at build time. A project-level publication license and production legal approval are separate gates.

See [sprint evidence](FRONT_DOOR_EVIDENCE.md) for observed checks and unresolved release items.
