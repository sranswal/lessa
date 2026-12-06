# Sprint 05 · Controlled pilot and release engineering

28 November 2026 IST. Baseline `db2f17f` on `feature/lessa-sprint-04`.
Development branch `feature/lessa-sprint-05`. Staging and publication require separate approval.

| Stage | Evidence |
| --- | --- |
| Understand | Inspected the deployment and account runbooks, product requirements, actual Git state, role SQL, PostgreSQL adapter, CI, and Sprint 04 results. |
| Plan | Make a same-origin candidate with a strict worker, test the reviewed role as a real login and TLS under a disposable CA, then exercise public and learner routes without paid providers. |
| Build | Added the pilot launcher, verified TLS and role checks, nginx template, release manifest and packager, reachable-history scanning, and accessibility fixes. |
| Test | Backend, independent PostgreSQL, browser and release checks are listed below. |
| Review | Reviewed role privileges, secure cookies and exact origins, credential handling and history, and instructional whiteboard semantics. The backend resumes committed board and transcript boundaries. |
| Document | Updated the [deployment](../../operations/deployment.md), [database runtime](../../operations/database-runtime.md), [authentication](../../guides/authentication.md) and [lifecycle index](../../codex/README.md). |
| Ship | A local release candidate can be built from committed sources and verified with a SHA-256 manifest. External deployment is unapproved. |
| Automate | CI fetches reachable history, checks dependencies, enables TLS in disposable PostgreSQL, runs deterministic browser coverage, and packages the tested static builds. Hosted execution is unverified. |

## Release gates

| Gate | Classification | Candidate requirement and current boundary |
| --- | --- | --- |
| Restricted runtime and separated migrations | Code implemented, external approval required | Exact SQL reviewed and exercised on disposable PostgreSQL. Approve hosted role creation, password and login separately. |
| Verified PostgreSQL TLS | Configuration required | Disposable trust and hostname tests pass. Install the approved project's downloadable CA and verify the exact database hostname. |
| Email confirmation and recovery | Configuration and manual acceptance required | Hosted settings showed email enabled and automatic confirmation disabled. Approve SMTP and test inboxes. |
| Google OAuth | Configuration and manual acceptance required | The approved project reports Google disabled. Approve the OAuth client and test identities, then rehearse redirects and account mapping. |
| HTTPS and WSS ingress | Code implemented, external approval required | Approve a host, certificate, ingress and distinct pilot configuration. Rehearse clean-browser acceptance and rollback on that host. |
| Accessibility | Code implemented, manual acceptance required | Keyboard focus and semantic names are checked in Chrome. Screen-reader, full zoom and contrast checks remain. |
| Publication and hosted CI | External approval required | Approve a remote and publication rights. Rehearse the release workflow on the candidate SHA. |
| Public launch and challenge | Product/legal eligibility unresolved | Privacy, intended audience and provider permission, asset rights and organizer ruling remain open. |

## Repository publication review

The initial checkout contained untracked inventory and assets. They were kept outside
the commits and release archive. The reachable path inventory showed no tracked
.env files other than the example, database dumps, MP4 files or archives in the
reviewed history. The credential scanner checks named token, key and DSN formats in
all reachable text trees and prints only commit/path matches. It cannot certify the
absence of unrecognized formats, binary content, or secrets in external systems.
Fonts include the checked-in OFL notices. The Lessa mark and icons are tracked assets.
Project licensing and permission to publish the brand and historical assets still need
an owner decision. No new publication license was inferred. The historical development
and submission timeline remains intact.

## Candidate and measured checks

Candidate source SHA `1199f3e773360fd4ef3dc41824544ef8dca588b9`.
Archive `lessa-pilot.zip`, 219 entries including the manifest. SHA-256
`c68464de405f3e231c3f9c897929253099d7ae3d396c76a17cfbfe56e0dbbb28`.
The archive and every manifest entry were checked before extraction.

- Backend `python -m pytest -q -p no:cacheprovider` with dotenv disabled and a
  disposable test directory. 119 passed, 4 gated skips.
- PostgreSQL 17 with a disposable database and short-lived CA. Three tests passed.
  The restricted role used certificate-verified TLS, a separate owner/migration
  connection, and the exact runtime SQL. Schema creation and catalog and migration
  updates were denied. Signup, classroom and assessment persistence, restart, and
  deletion were accepted. Wrong-hostname and unrelated-CA connections failed.
- The extracted release was smoke-tested using HTTPS/WSS ASGI requests, fixture
  identity, and an actual restricted PostgreSQL login over verify-full. The
  launcher served health, the landing page and Flutter deep links, denied an
  unexpected Host and cross-origin writes, set a Secure HttpOnly SameSite=Lax
  cookie, upgraded the authenticated lesson, and saved its board. This check
  used ASGI request schemes. It did not terminate HTTPS through a public nginx
  ingress or verify external WSS networking.
- Chrome passed five public/seeded tests and the managed adaptive return-visit
  suite against the same-origin release build. Verified keyboard skip-link
  focus and visible outline, JavaScript-free transcript, small-screen layout,
  reduced motion, onboarding, incorrect-to-correct targeted practice, evidence
  persistence, transcript and board restoration, socket loss and reconnect,
  abrupt tab closure, the accessible Whiteboard heading, rapid duplicate-keypress
  suppression, and two-user isolation. The browser typed both assessment answers
  using Chrome keyboard events after semantic-input fill proved unreliable.
  Synthetic screenshots were saved
  under the configured LESSA_SCREENSHOT_DIR.
- The backend expiry test closed an open lesson after expiring its session. A
  disposable child process exited during scripted whiteboard delivery before
  the turn-complete frame. A fresh backend startup restored the committed board
  and transcript. Assessment retry coverage checked for duplicate attempts.
- Flutter analysis and same-origin Web build passed, with a font-assets warning.
  The direct Flutter Chrome runner was blocked by the missing Windows Visual C++
  toolchain required by SoLoud. Next.js build and TypeScript passed. Four Node
  media bridge tests passed. pip check passed and npm audit reported zero
  vulnerabilities.
- A fresh local clone of the candidate installed locked npm dependencies, passed
  TypeScript, and resolved the Flutter lockfile from the local cache. The
  packaged worker smoke used the installed Python runtime and dependencies.
- Hosted Supabase auth settings responded successfully. The approved development
  DSN had no explicit CA and its system-trust verify-full probe failed certificate
  validation. The Sprint 04 hosted owner-connection integration remains historical.
  No hosted grant, login, TLS, SMTP, Google or deployment setting changed.
- Workflow YAML parsed locally. Hosted Actions, live ingress syntax, real mail
  delivery, OAuth consent and provider redirects, actual screen-reader traversal,
  browser zoom/contrast audits, and challenge eligibility remain open.
