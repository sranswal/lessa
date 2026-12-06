# Run Lessa locally

Run the website and classroom on one local server. The default demo is silent, synthetic and provider-free.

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
a fresh database. Follow the [judge walkthrough](guides/demo.md#current-provider-free-judge-walkthrough).
The identity fixture additionally needs the committed `backend/tests/identity_fixture.py`;
use the complete source release for it, not the restricted pilot runtime ZIP.

For tests, install Chromium with `cd web && npx playwright install chromium`.
Run backend pytest from `backend`, then `python scripts/test_flutter_components.py`
from the root. The component harness avoids the native SoLoud build hook; full
native audio tests still need the platform C++ toolchain. Browser checks and their
fixture modes are defined in `.github/workflows/front-door.yml`; recovery supports
`LESSA_TEST_PYTHON` to select the installed Python interpreter on any platform.

The public classroom preview is interactive and silent. It does not require sign-in, API calls, sockets, microphone, or a provider. Optional narration and a dark theme were deferred. To exercise the existing classroom, start a scripted Mathematics lesson from the signed-in app.

## Next steps

See [contributing](contributing.md) for checks, [release instructions](submission/release-notes.md) for prebuilt setup, and [deployment](operations/deployment.md) for managed hosting.
