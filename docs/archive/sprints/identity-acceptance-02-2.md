# Sprint 02.2 · Identity acceptance closure

Baseline `653d43d`, branch `feature/lessa-identity`, dated 28 November 2026 IST.

| Stage | Evidence |
| --- | --- |
| Understand | Confirmed email confirmation remains enabled, Google is disabled, and no inboxes are approved for delivered mail. Reviewed FastAPI identity, Google PKCE, PostgreSQL, and the earlier consolidation. |
| Plan | Keep the current identity architecture. Close code and fixture work while deferring dashboard dependencies. Prepare reviewed SQL and keep migration ownership separate from runtime. |
| Build | Added resend and generic mail acknowledgements, process-local attempt budgets, callback state validation, and a fail-closed verify-full setting. Prepared explicit database grants. |
| Test | Final deterministic backend 110 passed, two gated integrations skipped. Hosted Supabase acceptance separately passed in 79.20 seconds without the retired database variable. It used generated links, sent no email, and covered two-user isolation, onboarding, board restoration, refresh, revocation, deletion, and restart. Chrome passed five seeded tests and one identity fixture journey including resend. Node bridge tests passed all four. Flutter analysis, static Next.js build and TypeScript passed. |
| Review | Diagnosed an actual hosted confirmation failure as an issuance-clock mismatch. Added a five-second issuance tolerance and retained strict expiry. Verified expired/invalid fixture links have identical responses, callback state rejects replay and mismatches, and a verified new provider subject becomes a student regardless of role claims or an email matching another subject. |
| Document | [Auth dashboard instructions](../../guides/authentication.md), [identity architecture](../../architecture/identity.md), [data isolation](../../architecture/data-isolation.md), [runtime role](../../operations/database-runtime.md), and [deployment](../../operations/deployment.md). |
| Ship | Local build validation only. No production deployment or provider dashboard changes. The previous database was neither accessed nor modified. |
| Automate | Existing CI picks up the deterministic backend and browser tests. Hosted Supabase tests remain explicitly gated. GitHub Actions was not run. |

## Remaining launch gates

- **Delivered email.** No inbox was approved and no email was sent. Verify SMTP delivery and actual signup, resend, and recovery emails through approved inboxes.
- **Google OAuth.** The project reports Google disabled. Fixture callback results cover local state, PKCE handoff, same-subject stability, and default role. Real Google sign-in and provider-side linking are pending.
- **Verified TLS and restricted login.** Current direct endpoint accepted TLS require for the regression. Public/system trust could not verify the certificate chain, and the project CA was unavailable. Tested the reviewed SQL in a rollback-only hosted transaction using SET LOCAL ROLE. Catalog reads and learner writes passed. Schema creation and catalog/marker mutations were denied. No role or grant persisted, and no restricted login was used at application startup.

This sprint used repository inspection, official-source research, shell and browser verification, hosted integration, SQL review and Git. The lead chat recorded `gpt-6.2-sol`. The preceding Sprint 02.1 evidence was preserved.
