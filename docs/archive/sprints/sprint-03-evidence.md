# Sprint 03 · Personalized learning

28 November 2026 IST. Source baseline `fd096d3` on `feature/lessa-identity`. Development branch `feature/lessa-sprint-03`. Implementation commit `766a323`.

| Stage | Evidence |
| --- | --- |
| Understand | Inspected Flutter navigation and teaching, account routes, learner API, catalog, permission boundaries, profile persistence and earlier verification. Existing curriculum, classroom and assessment capabilities informed the implementation. |
| Plan | Reuse the learner API, managed session and subject workspaces. Add views over owned saved data and extend the existing identity journey. |
| Build | Home, Subjects, My Classes, Practice, Progress and Profile share the Flutter theme and responsive workspace shell. The assessment summary counts completed sessions by kind. My Classes can restore archived conversations across subjects. |
| Test | Isolated backend suite, Flutter analysis and Web build, Next.js static build, TypeScript, browser media unit tests, and Playwright with synthetic identities. |
| Review | Fixed the Mathematics-only archive filter, retried identity discovery after startup failure, displayed completed diagnostic results without another answer form, and avoided refetching curriculum on classroom returns and thread changes. Removed a global averaged mastery percentage and retained the existing concept evidence. |
| Document | This entry extends the [existing lifecycle index](../../codex/README.md). The [loopback build guide](../../getting-started.md) and [identity launch modes](../../guides/authentication.md) remain the setup reference. |
| Ship | Built static assets and ran a loopback fixture at `http://127.0.0.1:18765/app/`. This sprint made no production deploy, migration, or data write. |
| Automate | The existing Front Door CI workflow already runs the extended identity Playwright test against the local fixture. No hosted execution was triggered. |

## Architecture and data

Next.js still serves the public front door and secure account flows. Flutter serves the learning application under `/app/`. Same-origin FastAPI gates learner data and lesson sockets through the existing browser identity. PostgreSQL retains learner records in the private schema. The local Playwright fixture uses a GoTrue stand-in, scripted teaching and temporary SQLite. The existing `GET /api/learner` response adds a grouped count of completed assessment sessions with an explicit learner predicate. No schema or migration change was required. The learner intelligence and whiteboard protocol are reused.

## Observed local checks

- Backend with dotenv disabled and a unique temporary test directory under backend/data. 110 passed and 2 environment-gated tests skipped.
- The dedicated loopback PostgreSQL 17 integration test passed separately using a disposable cluster, port 15433, and the fixture database lessa_test. It covered migration, privileges and rollback. The browser identity suite used SQLite.
- Flutter analysis passed and the local web bundle built. The build emitted a font-assets warning. Direct Flutter Chrome tests were blocked by the SoLoud native asset hook because the Windows Visual C++ toolchain is missing.
- Next.js static export and TypeScript check passed. Node browser media bridge tests passed, 4 of 4.
- Playwright Chrome public and seeded flow passed all five tests. The managed Chrome journey passed in a separate run. It used two synthetic browser contexts, refreshed interrupted onboarding, simulated a dashboard HTTP 500 and retried, opened My Classes on mobile, selected Mathematics and Real Numbers, started the Prime factorization class, received whiteboard events, submitted a scored quiz in Flutter, verified learner progress and isolation, recovered the password, signed in again, resumed the saved class, and verified preferences after refresh before account deletion. The final rerun also restored an archived Physics classroom through Flutter.
- The scored classroom and fresh and returning dashboards were inspected. Playwright saved them as `lessa-identity-scripted-classroom.png`, `lessa-identity-dashboard.png`, `lessa-identity-dashboard-mobile.png` and `lessa-identity-dashboard-returning.png` in the configured `LESSA_SCREENSHOT_DIR`.
- Representative commands were `python -m pytest -q -p no:cacheprovider`, `flutter analyze --no-pub`, the Flutter build from the Front Door guide, `node --test test/live_teacher_bridge_test.cjs`, `npm run build`, `npm run check`, and the Playwright Front Door and identity specs against their respective local launch modes. The first sandboxed backend run hit temporary-directory ACL errors. The isolated elevated run used a writable scratch directory and completed.
- Contrast and accessibility use the shared Lessa theme, Flutter Material controls and semantic headings. Dedicated keyboard and screen-reader audits and quantitative performance profiling are still pending.

## Open acceptance

Real delivered email, Google OAuth, a restricted PostgreSQL runtime login, PostgreSQL verify-full TLS, hosted Actions, staging, school-age live AI eligibility and Codex challenge eligibility remain open. No hosted Supabase acceptance was rerun in this sprint. The Windows Flutter test dependency remains open. Playwright exercised the classroom’s built-in question action. Free-form composer input, full keyboard traversal and stress-testing abrupt tab closure were outside the verified browser path.
