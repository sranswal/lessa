#!/usr/bin/env bash
# Build the same-origin application on Render's native Python runtime.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
export NEXT_TELEMETRY_DISABLED=1

python -m pip install -r backend/requirements.txt
python -m uvicorn --version
npm --prefix web ci
npm --prefix web run build

LESSA_FLUTTER_SDK="$(mktemp -d)"
git clone --depth 1 --branch 3.47.5 https://github.com/flutter/flutter.git "$LESSA_FLUTTER_SDK"
export PATH="$LESSA_FLUTTER_SDK/bin:$PATH"
flutter config --no-analytics

cd flutter_client
flutter pub get --enforce-lockfile
flutter build web --no-pub --base-href /app/ --no-web-resources-cdn --dart-define=LESSA_WS_URL=same-origin

test -f build/web/index.html
test -f ../web/out/index.html
