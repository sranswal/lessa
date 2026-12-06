# Sprint 06 · Hosted pilot acceptance preparation

29 November 2026 IST. Status is **partially complete**. The hosted pilot remains
gated by project access, approval and infrastructure. The release was evaluated
with synthetic data and scripted teaching.

## Source and artifact

| Item | Recorded value |
| --- | --- |
| Branch | `feature/lessa-sprint-06`, branched from `3852eaf1cf315867ec6aeeb24de13fc20b22e76e` |
| Sprint 05 artifact source | `1199f3e773360fd4ef3dc41824544ef8dca588b9`, historical digest in [Sprint 05](sprint-05-evidence.md) |
| Sprint 06 release source | `818cee2fb17b0045c701f673449e4fe70a9a77b3` |
| Sprint 06 archive SHA-256 | `abbc2e28caa134e9be27246937413b47415a419163bd101b2b32b1cf62c4fdb7` |
| Local artifact | `backend/data/sprint06-release-818cee2/lessa-pilot.zip`, companion digest and local ingress screenshots alongside |

Two packages from the same built inputs produced identical bytes. The extracted
archive matched the release Git SHA and all 220 file digests plus the manifest.
The extracted pilot completed two application lifespans with the restricted
disposable PostgreSQL login over verify-full. Health, landing, preview, Flutter
deep links and asset handling, unauthenticated REST and wrong Host behaved as
expected. This startup used an ASGI client and the installed Python environment.
Use [deployment](../../operations/deployment.md) and [the staging rehearsal](../../operations/staging.md)
for the build, archive and environment instructions.

## Measured results and remaining gates

| Check | Observed result and remaining work |
| --- | --- |
| Backend | `python -m pytest -q -p no:cacheprovider --tb=short tests` passed 119 tests with four gated skips. The first sandboxed runs hit temp-directory ACL failures and checkout-local generated snapshots. The successful rerun used explicit test discovery under the desktop account. |
| PostgreSQL role and TLS | Three tests passed on disposable PostgreSQL 17 using the committed role SQL. Verified restricted login, marker and DDL denial, valid certificate, wrong CA and hostname rejection, restart persistence and deletion. The final read-only preflight SQL ran against the local provisioned schema. |
| Hosted DB | The configured DSN lacks an explicit project CA. Download the approved project’s root CA from Database Settings → SSL Configuration, install it at an absolute worker path and run the read-only owner verification. Then approve the exact SQL, password, LOGIN and NOLOGIN operations in [the DB runbook](../../operations/database-runtime.md). Hosted role, verified TLS and persistence remain pending. Existing credentials were retained. |
| Hosted Auth settings | Read-only `/auth/v1/settings` returned HTTP 200. Email was enabled, automatic confirmation was disabled, and Google was disabled. Exact Site URL, redirect list, templates, SMTP and rate limits require dashboard review. |
| Email and OAuth | Delivered email is blocked by missing sender and inbox approvals. Google consent and callback are blocked by the disabled provider and missing approved client and test identity. Local callbacks, PKCE, replay, expiry, enumeration and role coverage came from fixtures. |
| Frontend | Next.js 16.4.6 export and TypeScript passed under Node 24. Flutter 3.47.5 analysis and same-origin Web build passed with a Cupertino font-assets warning. Four Node media-bridge tests passed. |
| Loopback HTTP browser | Five public/seeded and one managed-learning Chromium test passed. Port 18765 was occupied, so the same assertions and fixture ran from temporary copies with their test port changed to 18766. The existing server was left running. |
| Loopback HTTPS/WSS | nginx 1.30.8 loaded the Sprint 06 template with temporary loopback addresses, a local CA, and an explicit tester CIDR. Public routes, tester gating, forged forwarded IP rejection, Flutter refresh and missing assets, health, unauthenticated REST, foreign Origin denial, the 1 MiB body limit, request and connection 429 responses and recovery, unauthenticated WSS rejection, and secure cookies passed. Chromium pinned the localhost fixture certificate and Node trusted its CA. The adapted identity suite passed through nginx over WSS, with the in-process identity fixture and SQLite. |
| Adaptive learning and isolation | The local HTTPS/WSS fixture exercised onboarding, assessment, recommendation, correct targeted practice, progress evidence, login return, classroom and board restoration, and two-learner isolation. Public preview provider independence was exercised by the loopback public browser suite. |
| Failure recovery | Local browser suite passed socket loss and reconnect plus abrupt tab closure. Backend tests passed open-socket session expiry and fresh-process restoration of committed classroom state. Staging worker restart and recovery remain pending. |
| Hosted deployment and browser | No staging URL. Approval is needed for the Linux host, DNS/TLS, approved tester egress and synthetic Supabase project access. Run the [staging rehearsal](../../operations/staging.md) from external tester and non-tester networks after approval. |
| Clean-clone setup | A temporary Git clone on the release SHA passed locked offline npm installation, TypeScript, and locked offline Flutter dependency resolution. The existing Python environment passed pip check. |
| Hosted GitHub Actions | No approved remote. The existing workflow can run backend, frontend, browser and PostgreSQL tests and packaging. Hosted results remain pending. |

## Accessibility

Automated and browser-interaction coverage includes visible skip-link focus,
the opening tab order, reduced motion, Flutter whiteboard heading semantics
and a static transcript usable without JavaScript. Landing, preview and login
fit at 640 and 320 CSS pixels without horizontal page overflow. The sampled
landing primary action measured 7.19:1 foreground/background contrast and
at least 44 CSS pixels in each dimension. After incorrect fixture credentials,
the generic login error was visible with the alert role. Source inspection
confirmed explicit Flutter descriptions for equations and drawing objects.
Actual screen-reader
traversal, spoken announcement quality, browser menu zoom at 200% and 400%,
and full classroom contrast and touch target coverage remain pending.

## Publication review

The reachable-history scanner reported zero matches for its known credential
patterns across the 18 commits reachable at the release source. A reachable-path
inventory found no candidate database dump, archived release, video or private
key. The app’s runtime SQL was inspected separately. Project-local dotenv files,
old scratch snapshots, untracked assets and generated outputs were excluded
from Git publication and the release inputs. The manifest explicitly covers the
built frontend output shipped in the ZIP. The scan covers known text formats.
Binary provenance and unfamiliar secret formats require manual review.

The tracked font families include their OFL notices. The Next.js brand outputs
are built from tracked assets under the existing asset pipeline. The owner
still needs to confirm the project license, rights to publish the brand and
historical assets, and that historical files contain no confidential employer
material or private student data. Keep the genuine imported baseline and all
eligible historical commits. Publication and pushing require explicit approval.

## Codex lifecycle

| Stage | Evidence |
| --- | --- |
| Understand | Read the user’s sprint brief, active checkout, code and runbooks, auth integration, reachable history and prior evidence. |
| Plan | Sequenced CA and read-only preflight before role approval, then separate candidate credentials, tester access, identity and staging acceptance. |
| Build | `1e02317` adds tester-gated nginx, preflight and staging runbook. `818cee2` expands effective permission checks. |
| Test | Recorded backend, PostgreSQL, Next.js, Flutter, Chromium, nginx, release and accessibility results here. |
| Review | Reviewed the effective-runtime grant assumptions, private boundary, release payload and history. Local technical review is in the Codex chat. Human publication and hosted approvals remain pending. |
| Document | [Staging](../../operations/staging.md), [deployment](../../operations/deployment.md), [database](../../operations/database-runtime.md) and this release record. |
| Ship | SHA-bound, verified local archive at the recorded path. Approved hosting and distribution pending. |
| Automate | Reused tests, history scanner and packager using shell automation. Ran local fixture TLS, nginx and browser checks. Hosted CI pending. |

The recoverable desktop Codex chat is **Prepare Lessa Sprint 06 pilot**, dated
29 November 2026 IST. The exact model identifier was unavailable in the chat
metadata inspected for this sprint. Older identifiers are retained with their
original attribution in the [lifecycle index](../../codex/README.md).

The local Git timeline starts with the imported baseline `897dfeb` dated 27
November 2026, followed by development on 27–28 November and this sprint on
29 November. Earlier records report a previous hackathon entry and historical
deployment at `try-lessa.vercel.app`. Original work predates this sprint.
The exact prior entry date and approved public claims require owner verification.
Confirm the intended competition’s official rules and seek a written organizer
ruling on its one-month eligibility and prior reuse. Public-repository and
submission requirements remain open. The local ZIP is engineering evidence.

## Readiness decision and Sprint 07

Lessa is **not publicly launch-ready**. Close the approved CA and hosted role
gate, deploy behind the tester allowlist and repeat the complete hosted journey.
Complete delivered mail and OAuth if approved, actual assistive-technology
acceptance and restart/recovery. Finish publication-rights review and hosted CI
on the approved release SHA. Keep privacy, audience, age and teaching-provider
eligibility gates open pending authorization. Resolve organizer eligibility
independently of the pilot.
