# Working on Lessa

Read [AGENTS.md](../AGENTS.md) and [getting started](getting-started.md).
Keep changes focused, preserve uncommitted work and use Conventional Commits.
Never commit credentials, local databases, generated builds or raw chat exports.
See [notices](../THIRD_PARTY_NOTICES.md) for the current licensing boundary.

## Verification

Run relevant focused checks first. Runtime changes need a final full regression;
documentation-only changes need links, packaging paths and presentation checks.

```sh
# From backend, with its environment activated
python -m pytest -q

# From the repository root
python scripts/test_flutter_components.py
node --test flutter_client/test/live_teacher_bridge_test.cjs
python scripts/check_docs.py

# From flutter_client
flutter analyze --no-pub

# From web
npm run check
npm run build
```

The component harness avoids SoLoud's native build hook, but does not establish
hardware audio acceptance. Browser suites exercise the compiled application.
Build both frontends first and install Chromium from `web` with
`npx playwright install chromium`.

| Browser suite | Fixture |
| --- | --- |
| `front-door.spec.ts` | `python -m front_door` from backend |
| `identity.spec.ts` | `python -m front_door --identity-fixture`; `LESSA_TEST_IDENTITY=true` |
| `recovery.spec.ts` | Owns a temporary backend; `LESSA_RECOVERY_TEST=true`; run `npm test -- --config recovery.config.ts` |

`LESSA_TEST_PYTHON` selects recovery's Python interpreter; `PLAYWRIGHT_CHROME`
selects an installed browser. [GitHub Actions](../.github/workflows/front-door.yml)
is the executable CI reference. Use synthetic data only.

## Releases

```sh
python scripts/scan_release_history.py --history
python scripts/package_pilot.py --source-only backend/data/release/lessa-source.zip
# Requires tested frontend builds:
python scripts/package_pilot.py backend/data/release/lessa-pilot.zip
```

Packaging requires a clean tracked worktree. Verify the recorded SHA and
checksums. See [submission readiness](submission/readiness.md) before publishing.
