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
| Document | Updated the [deployment](../DEPLOYMENT.md), [database runtime](DATABASE_RUNTIME.md), [authentication](AUTHENTICATION.md) and [lifecycle index](product-2.0/CODEX_EVIDENCE_PLAN.md). |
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
