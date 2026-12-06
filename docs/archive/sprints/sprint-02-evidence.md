# Codex evidence · Sprint 02 · Individual learning

28 November 2026 IST. Baseline `3c6fef6` on `feature/lessa-front-door`. Sprint branch `feature/lessa-identity`. Existing untracked workspace inventory and media were preserved.

| Stage | Evidence |
| --- | --- |
| Understand | Reviewed AGENTS.md, the ten discovery notes, Front Door docs, the current workspace schema, learner ownership queries, demo role switches, and the baseline Flutter and public route boundaries. The target is an individual learner with persisted onboarding and classes, with no unrestricted AI access. |
| Plan | One FastAPI-owned browser session for the same origin, Supabase for account proof, existing PostgreSQL for learner data, additive migration, strict managed/demo separation and isolated deterministic tests. A shared backend cookie replaces the need for independent managed browser storage. |
| Build | Source changes and commit on the sprint branch. Account forms, settings, five-step onboarding, managed dashboard entry, provider adapter, session lifecycle, server-side authorization and deletion. |
| Test | Separate existing regression checks, signed provider-double and temporary database tests, and browser fixture tests. Actual Supabase and PostgreSQL verification are pending an approved isolated environment. |
| Review | Rejected untrusted role/profile fields, bound Google reauthentication to the current account, added exact Origin and no-store, encrypted upstream credentials, closed revoked sockets and blocked live providers for managed accounts. Fixed a browser error parsing successful empty deletion responses and removed unavailable live actions from the managed dashboard. |
| Document | [Authentication](../../guides/authentication.md), [identity architecture](../../architecture/identity.md), [profiles](../../guides/profile.md), [onboarding](../../guides/onboarding.md), and [data isolation](../../architecture/data-isolation.md). |
| Ship | Local static export and Flutter Web bundle with loopback launcher. No hosted service, external account, production migration, or publication. |
| Automate | Updated [GitHub Actions](../../../.github/workflows/front-door.yml) to run the new backend tests and managed identity browser fixture separately from the existing demo browser run. A hosted run has not occurred. |

## Dependency and security review

Added pinned pyca/cryptography 50.0.2 for Fernet-authenticated encryption using the library’s maintained API. Upstream is dual licensed Apache-2.0 or BSD-3-Clause. Existing httpx provides TLS transport. The fixture exercises cryptographic verification at an in-process GoTrue stand-in while checking actual application request and persistence paths. Real provider key rotation, email templates, OAuth, and production execution remain separate acceptance checks. No npm dependency was added. [Cryptography package](https://pypi.org/project/cryptography/50.0.2/) · [Supabase verified user endpoint](https://supabase.com/docs/reference/javascript/auth-getuser)

The browser tests use only synthetic data and generate local screenshots. Preserve provider-free preview evidence and never export auth traces containing passwords, mail hashes or cookies. The deploy guide must also enforce callback log redaction, strict CSP rehearsal, backup deletion replay, approved abuse budgets and protected provider secrets. Existing Gemini API eligibility remains a launch blocker for the intended school-age audience. Build with Codex eligibility and older development history remain unresolved and intact.

## Observed results

- Baseline backend before the new identity tests ran locally with isolated SQLite. 96 passed.
- Final `pytest -q -p no:cacheprovider --basetemp <unique-temp-dir>` with dotenv and credentials disabled. 100 passed in 71.65 seconds, including four new fixture identity tests.
- Chrome Playwright default-seeded Front Door suite. Five passed in 8.4 seconds.
- Chrome Playwright, `LESSA_TEST_IDENTITY=true`, isolated managed fixture. One end-to-end test covering two browser contexts passed in 13.2 seconds. It exercised registration validation, captured-mail verification, login failure, direct protected access, onboarding interrupted by refresh, two dashboard identities, scripted board save and restore, sign out, recovery and reset, returning login, settings, and deletion. The database fixtures cover foreign access and invalid or stale sessions separately.
- Flutter analysis and release web build passed. The four browser bridge tests passed. Sprint 01 component results remain historical and were not rerun here.
- Next.js static export and TypeScript checks passed. GitHub workflow YAML parsed locally with ten steps.
- Captured registration, login, onboarding and the new learner dashboard using synthetic data. Screenshots are local artifacts outside Git.

Codex capabilities used include repository inspection, official-source research, source and docs edits, local shell, deterministic pytest and Playwright, screenshots and Git operations. The lead Codex model recorded in chat metadata was `gpt-6.2-sol`.
