# Sprint 04 · Learning continuity and pilot readiness

28 November 2026 IST. Baseline `a1aec49` on `feature/lessa-sprint-03`. Branch `feature/lessa-sprint-04`. Implementation commit `840671b`.

| Stage | Evidence |
| --- | --- |
| Understand | Inspected the existing learner decision rules, curriculum, assessment idempotency, browser authorization, hosted fixture, and Sprint 03 evidence. Recommendations had reasons but generally led to a classroom. The composer cleared drafts as soon as the browser queued them. |
| Plan | Map existing rule outcomes to real activities, verify incorrect-to-correct evidence with a returning learner, and preserve drafted text while documenting the persistence boundary. |
| Build | Recommendations identify the existing activity, Progress lists recent correct answers after earlier misses, and scripted chat shows recovery controls and retains the draft until the server completes the turn. |
| Test | See local and hosted results recorded below. |
| Review | The Flutter workspace reuses existing semantic diagram labels and written lesson content. Errors announce via a live region. No schema or provider change. |
| Document | This entry extends the [lifecycle evidence index](../../codex/README.md) and [staging and runtime runbook](../../operations/database-runtime.md). |
| Ship | Local release candidate and generated browser evidence. Public launch remains gated. |
| Automate | The existing Front Door workflow runs the extended browser journey. Added a focused credential-format scan and Python dependency consistency check. |

## Persistence contract

A board batch is committed server-side before delivery. A completed chat turn writes
the transcript and learner checks before the completion message. Board and message
commits have separate transaction boundaries. Closing the transport may leave a
committed board update with an interrupted or absent response. Reconnecting reloads
saved history, then synchronizes with the authoritative board snapshot sent by the
socket. The browser keeps unresolved composer text while the classroom stays open.
A refresh or tab closure discards a browser-only draft. An in-flight question may have
committed even if the acknowledgement was lost. Check history before resending.
Assessment retries use the same assessment ID and return the already committed
result without recording a duplicate attempt.

## Performance notes

The dashboard keeps the existing learner-scoped summary and browser catalog reuse.
Assessment returns refresh the learner summary and thread list without fetching the
catalog again. The Recent improvements section scans the bounded recent-evidence
response and requires no extra request. Existing indexes cover learner concept attempts,
student threads, and messages in a thread. Thread details still return full saved
transcripts and board replay events. Long conversation pagination and realistic replay
profiling remain open. One desktop Chrome loopback reload observed one request each for identity configuration (4 ms), profile (18 ms), catalog (60 ms), threads (31 ms), and learner summary (42 ms). These are single-request durations with SQLite, not end-to-end timings or hosted performance targets.

## Observed acceptance

- Deterministic backend, with dotenv disabled and an isolated scratch directory,
  passed 110 tests with two environment-gated skips. The disposable PostgreSQL 17
  migration, privilege and rollback test passed separately.
- Chrome passed five public and seeded tests and the managed return-visit test.
  The learner missed Prime factorization, saw the saved-evidence reason on Progress,
  opened targeted practice, answered correctly and received a different next
  recommendation. Retrying submission recorded no extra attempt. A new login
  restored the same evidence and recommendation. A second learner could not access
  the classroom, board or assessment. The local browser fixture used SQLite.
- The classroom sent a typed multiline question with Enter and persisted the actual
  text. Native socket closure triggered reconnect and session recovery. A separate
  tab was closed while an active lesson was open, and its committed board and
  transcript were unchanged. No live teaching provider was invoked.
- Flutter analysis and the Web build passed. The Flutter Chrome unit runner was blocked
  by the missing Windows C++ toolchain required by SoLoud. The Web build emitted a
  font-assets warning. Next.js static build and TypeScript passed. Four Node media
  bridge tests passed.
- npm audit reported zero vulnerabilities, pip check found no broken requirements,
  and the tracked-file credential format scan found no matches. The scan is scoped
  to the patterns in the workflow and does not establish a clean Git history.
- Hosted Supabase Auth and PostgreSQL acceptance passed in 104.30 seconds using two
  synthetic aliases, generated confirmation and recovery links, and cleanup scoped to
  the test identities. It verified onboarding, revised evidence, the next recommendation
  and profile persistence after restart, board restoration, learner isolation, provider
  refresh, socket revocation, expiration, recovery and deletion. The managed lesson
  stayed scripted. The application used its existing TLS require default. A separate
  read-only verify-full connection using system trust failed certificate validation.
  The project CA and verified restricted runtime login remain outstanding.
- Playwright output includes dashboard, mobile dashboard, Progress, targeted revision,
  revision results and classroom screenshots in the configured LESSA_SCREENSHOT_DIR.

## Limits and release gates

The browser pass exercised keyboard entry and semantic controls. An assistive
technology audit, zoom and contrast measurement, and keyboard traversal across the
full classroom and assessment surfaces are still pending. The test did not force
backend restart during an in-flight board batch, browser offline mode, or a network
drop before transcript commit. Restart persistence and session revocation were
exercised through the hosted integration lifecycle fixture. Delivered email, Google
OAuth, project CA trust and verify-full, restricted PostgreSQL login, approved
staging, hosted Actions and an eligible AI deployment for the intended audience
remain open. The checkout has no Git remote. No PR was pushed, no hosted workflow
was triggered, and no remote infrastructure or grants were changed.
