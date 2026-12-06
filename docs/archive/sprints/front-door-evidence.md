# Codex evidence · Sprint 01 · The Front Door

Observed and proposed outcomes recorded 28 November 2026 IST on `feature/lessa-front-door`. The existing application started at `62f92ee`. Discovery was checkpointed at `fc31884`. The implementation is in `cde2a60` with a subsequent static navigation fix. Existing historical submission records are preserved. OpenAI Build with Codex eligibility remains unresolved.

## Lifecycle record

| Stage | Artifact and outcome |
| --- | --- |
| Understand | User approved the discovery architecture and requested public entry, local app integration and transparent auth availability. Inspected AGENTS.md, all ten discovery documents, tracked branding, current Git state, FastAPI startup, Flutter entry and lesson routes. |
| Plan | Used approved static Next.js, TypeScript, Tailwind, existing Flutter/FastAPI and prerelease single-origin feasibility. Adopted [discovery criteria P01–P06](../discovery/acceptance-criteria.md) for the local preview. Added direct and refresh checks for public routes and the Flutter shell, REST and signed-in socket smoke, both sample answer paths, no provider traffic, truthful account entry, and CI definition. Real-account acceptance can be blocked with precise evidence. |
| Build | Public routes, original brand derivatives, deterministic board and transcript, responsive design, isolated local launcher, browser tests, and workflow. Board example follows stable drawing/label/highlight semantics from the existing board protocol. Existing Dart and FastAPI application modules were preserved. |
| Test | See actual runs below. |
| Review | First browser run found missing Flutter assets returned 500. Routing now returns 404, missing public pages retain 404, and non-read methods on the Flutter shell return 405. Screenshot review found hero overflow at 390px. Fixed the grid’s minimum track size and added width checks. Scoped a browser locator to the active classroom after it also matched the hidden transcript. Reviewed React effect cleanup, keyboard controls, generated-file scope, and public preview network boundaries. |
| Document | [Local setup, routing and identity handoff](../../getting-started.md), this record, and a README entry. Public pages disclose local preview and pending account/live availability. |
| Ship | Locally served static export and Flutter build at http://127.0.0.1:18765/. Browser smoke verified functioning local route boundary using temporary synthetic SQLite. No external deployment, public publish or data migration. |
| Automate | [GitHub Actions workflow](../../../.github/workflows/front-door.yml) defined for push and pull requests with read-only contents access, pinned actions, offline app verification and no production credentials. Parsed locally. No GitHub Actions run occurred. |

## Observed checks

| Check | Result |
| --- | --- |
| Original Uvicorn startup and GET /health on isolated SQLite | Passed. Demo mode and SQLite were confirmed. |
| Backend pytest with dotenv disabled, no provider credentials and unique Windows temp paths | 96 passed in 63.39s. Initial default temp path was inaccessible to the sandbox and caused 27 fixture setup errors. Using an explicit unique `--basetemp` resolved them. |
| Node browser media bridge | 4 passed. |
| Flutter analyze --no-pub and Flutter release web build for /app/ | Analysis passed. Build succeeded on Flutter 3.47.5 / Dart 3.13.4 with the baseline Cupertino font warning. |
| Full Flutter Chrome widget command | Blocked by the Windows C++ toolchain missing for the existing SoLoud native hook. Browser smoke still rendered the actual Flutter release build. |
| Isolated Flutter component harness | All 18 unchanged Dart tests passed in the local Flutter test engine with the SoLoud hook excluded. The Chrome variant of that temporary harness stalled at loading and was stopped. The 18 passes are engine results. |
| npm run build and npm run check | Static export and TypeScript passed on Node 24.21.0. |
| npm audit --audit-level=moderate | Zero known vulnerabilities reported for the installed website lockfile at audit time. |
| npm test -- --workers=2 | Five Chrome checks cover all eight public route direct visits and refreshes, signup and login availability, no-JS transcript and keyboard access, responsive layouts, deterministic controls and both answer outcomes, no external requests, no microphone and no sockets in the preview, Flutter runtime render and reload, and authenticated scripted board events over the shared-origin WebSocket. The navigation regression check also rejects non-document HTTP failures. |
| Desktop and mobile screenshot capture | Chrome full-page screenshots at desktop 1440px and mobile 390px. Both had zero horizontal overflow. Brand asset loaded at both widths. Captures are local evidence artifacts, outside tracked source. |
| Workflow, dependency review and repository scope | Workflow parsed locally. Staged diff whitespace check and targeted secret-pattern check passed. See [dependency and asset notes](../../../THIRD_PARTY_NOTICES.md). Dedicated full-history and release-artifact scans remain release work. |

## Limits and review gates

Public account entry deliberately collects no credentials. Supabase, Google OAuth and two-learner isolation were not exercised. The local server uses synthetic legacy identity and a temporary SQLite database. Production PostgreSQL, HTTPS ingress, callback handling, full production CSP, real microphone/voice and provider calls were not run. Optional preview audio and a dark theme were deferred. Gemini audience restrictions remain a gate. Approved provider resources, legal copy, intended launch markets, account isolation and deletion are Sprint 02 decisions.

Codex metadata for the sprint recorded `gpt-6.2-sol`. Observed capabilities include repository inspection, source and documentation changes, upstream dependency research, shell testing, Chrome verification, screenshot capture, and local Git commits. Host usernames, tokens, student data and raw session transcripts are excluded from this record.

After the implementation commit, final server logs exposed failed Next.js route-data prefetch on the static file server. The follow-up switched brochure links to normal HTML navigation. This also lets the mobile menu reset naturally on navigation. Static export and TypeScript passed again, and the final browser run passed all five checks in 11.8 seconds.
