# Sprint 02.1 · Supabase infrastructure consolidation

## Understand and plan

Sprint 02 used Supabase for identity and left PostgreSQL configured under a Neon variable. The user approved one primary infrastructure provider to reduce configuration and operations across authentication, learner data and future storage. First inspect the dedicated project, initialize only a new application schema, verify application behavior using synthetic accounts and generated links, and preserve the previous project and data.

## Build and review

- `DATABASE_URL` is canonical, with explicit `LESSA_DB_PATH` overriding it for isolated SQLite. There is no cross-provider fallback. Existing learner tables and SQL are reused.
- The private PostgreSQL schema carries version markers and protection from frontend roles. A check-only startup mode avoids DDL after bootstrap. Runtime least-privilege DB login remains a staging requirement.
- Supabase key settings match the supplied names. FastAPI verifies JWT signature against the configured project’s JWKS with a bounded cache and unknown-key refresh, requires issuer/audience/subject/expiry, then checks current verified account state with GoTrue. New Supabase secret keys use server-only apikey authentication for admin endpoints. No provider tokens or credentials reach public builds.
- `--identity-postgres` is an explicit loopback launcher. It disables teaching-provider calls and uses persistent Supabase PostgreSQL. Email templates and delivery are separate verification steps.
- Early hosted acceptance reached the PostgreSQL learning flow and failed in the test harness when a restored-cookie name had two domains. The harness now copies the original domain/path cookie metadata. The change does not alter application cookies.

## Document, ship and automate

See [deployment](../../operations/deployment.md), [authentication](../../guides/authentication.md) and the [identity architecture](../../architecture/identity.md). The local release is the static site and Flutter bundle served with FastAPI on loopback. CI keeps SQLite and signed fixture tests separate from a credential-free job-local PostgreSQL service. Real Supabase acceptance is explicitly opt-in and does not execute in routine CI. No hosted workflow or public deployment occurred.

## Known scope boundaries

The project was accessed over its direct IPv6 PostgreSQL endpoint and HTTPS Auth API. IPv4 session-pooler access, dashboard SMTP delivery, Google OAuth, a production restricted DB credential and certificate verification need separate validation. The old Neon database was left uninspected to avoid unnecessary access to historical records. No decision has been made on deleting it or its backups.

## Observed hosted acceptance

- Preflight showed no prior application relations in the dedicated target. Initialized the private schema and repeated initialization successfully. All 29 application tables have RLS. The Supabase frontend roles lack schema usage and table DML. Anonymous access through Data API returned 406, and the signed-learner request was also rejected. Supabase-owned schemas were left alone.
- Direct PostgreSQL over IPv6 and TLS succeeded. An explicit SQL transaction rolled back as expected. The installed libpq did not establish verify-full using system roots, so the project certificate remains a staging requirement. The DSN was never switched.
- Hosted pytest acceptance passed once in 87.32 seconds after the cookie-jar harness fix. Actual provider-generated signup links confirmed two independent identities. Real login, key verification, invalid-signature rejection, refresh token rotation, generated-link recovery and reset, app expiry, logout, socket revocation, disabling and provider-side deletion passed. The test verified each learner's boards, assessments and evidence before cross-account requests were denied. Board and session state survived application lifespan restart and pool closure.
- Chrome separately verified an actual confirmation, onboarding, Flutter dashboard, cookie-authenticated scripted lesson with PostgreSQL board persistence, logout/login and provider deletion. The sanitized dashboard image is a local evidence artifact. Routine browser CI still uses the fixture.
- The hosted test removed the retired database variable from its process. The only PostgreSQL selector in runtime is `DATABASE_URL`. Removing the retired secret from the local runtime file is safe for this branch. Leave the previous project and backups intact.
- After synthetic-user cleanup, aggregate counts for learners, threads and sessions were all zero. Tombstones remain as designed.

The lifecycle used repository inspection, upstream documentation, secure configuration, source edits, remote acceptance probes, local builds, browser verification and Git. Secret values were excluded from outputs and screenshots.

## Regression and evidence

- Final deterministic backend suite passed 106 tests with two gated integrations skipped. The hosted integration ran separately and passed. The CI-only Docker/PostgreSQL job could not run locally because Docker and a local PostgreSQL service were unavailable.
- Chrome passed five seeded regression tests and one identity fixture journey, in addition to the separate real-provider browser smoke. Flutter analysis, release build, and 18 isolated component tests passed. Four media bridge tests passed. Next.js export and TypeScript checks passed.
- Added pinned MIT PyJWT 2.15.1 using the existing cryptography library. The regression suite exercised unknown-key JWKS rotation and forged signatures. The npm advisory scan reported zero advisories. The browser export scan checked 166 files for exact configured credential values and found zero matches.
- The Python advisory scan flagged only pip 25.0.1 in the workspace virtual environment. Updated pip to 26.2 and pinned the CI bootstrap to the same version. The repeated advisory scan and pip dependency consistency check passed. The staged credential-pattern and whitespace checks passed.
- The repository-root dotenv existed and contained the required provider and database keys. The backend-local dotenv did not exist. Appended a generated session encryption key without replacing any existing entries. Neither dotenv nor the older connection string is tracked.
- Lead Codex chat metadata records `gpt-6.2-sol`. Work took place on `feature/lessa-identity` after `ec33e8a`. This document is part of the consolidation commit. Prior competition eligibility is unchanged.
