# Lessa 2.0 product roadmap

Proposed sequence. Estimates are planning ranges for one developer and exclude organizer, provider and legal review delays.

| Phase | Scope | Exit evidence |
| --- | --- | --- |
| 0 · Discovery | Inspect the baseline, define product scope and decisions, identify risks and options. | Ten linked documents and a decision packet. |
| 1 · Independent entry slice · 1–2 weeks | Build the public landing and provider-free preview locally, verify Flutter under an app path, run a disposable identity and persistence spike, and add offline CI and browser smoke. | Preview isolated from provider traffic, verified route boundaries, recorded auth trade-off result and CI run. Public release follows in Phase 4. |
| 2 · Private real-account pilot · 2–3 weeks | Managed auth, verified email and Google, recovery, session lifecycle, roles, per-learner isolation, onboarding/preferences, deletion path, and honest dashboard. Preserve learning flows. | Two-user REST/socket isolation matrix, migration and rollback on synthetic data, browser sessions and deletion verification. Release scope remains approved pilot. |
| 3 · Learning reliability · 2–3 weeks | Paid session entitlements and quotas, microphone/recovery acceptance, language evaluation, practice/progress and study plan, accessibility remediation. | Deterministic regression and real device/browser evidence, cost ceiling tested, pilot usability review, stable resume. |
| 4 · Public release · approval-gated | Settings, policy copy and data-operation readiness, production release and on-call basics, accessible landing and learning flows, monitored staged access. | Release smoke and rollback rehearsal, verified rights and region/age policy, incident and deletion operations, approved URL or reproducible release. |

## First implementation sprint

1. Freeze a small public page and scripted preview timeline in a reviewed issue. Agree on browser routes, accessibility targets and allowed product claims.
2. After dependency approval, implement the candidate static website with keyboard-operable play, pause, replay, captions and opt-in local narration. Use one original math example and a text equivalent.
3. Verify local ingress and callback design without real accounts or API secrets. Exercise Flutter deep-link and reload behavior and keep the existing app flow intact.
4. After approval for disposable resources, prove managed auth with two synthetic identities, provider callback/recovery, session mapping, account separation and a one-time socket authorization spike. Limit this step to a disposable environment. Evaluate if backend session broker complexity changes the provider choice.
5. Run baseline regression suites, a first browser smoke, and an offline CI workflow. Record toolchain versions, actual failures and results, and a review of preview network traffic. Link evidence to the real commit when committed.

Defer public sign-up, migration of existing data, teacher video expansion, institutional roles, new curriculum coverage, and payments. The first sprint is successful with a discoverable preview and a defensible identity decision even if a provider spike is blocked and documented as such.

## Decisions requiring approval

| Decision | Recommended owner decision |
| --- | --- |
| Public stack and layout | Approve static Next.js/TypeScript with Tailwind as a conditional choice and Astro as the fallback. Approve any dependency and license additions before implementation. |
| Identity and infrastructure | Approve a disposable Supabase Auth and PostgreSQL spike, email sender and callback setup, first host budget, and environment isolation. Production migration and provisioning are separate decisions. |
| Audience and policy | Set launch countries, minimum age, pilot admission rules, product data purposes and retention. Approve the guardian/legal path before opening access to minors. |
| Live operating budget | Set account entitlement, maximum cost and provider concurrency, and decide who owns the kill switch and incident response. |
| Release and challenge | Confirm public claims, release/publishing authorization, provenance and organiser eligibility independently of the product roadmap. |

## Highest risks and triggers

- **P0 · Identity leaks.** Any crossed owner boundary blocks pilot access. Recheck child objects, background work and open sessions.
- **P0 · Provider eligibility and student privacy.** Gemini API terms restrict apps directed to or likely to be accessed by under-18s. Keep Gemini out of that release path. Approve provider eligibility, age and consent policy, and deletion handling before admitting minors. [Gemini API age requirements](https://aistudio.google.com/docs/terms#age-requirements)
- **P0 · Cost and availability.** No provider access without caps and an explicit fallback. A platform failing sustained WSS or restart tests is replaced before release.
- **P1 · Rendering divergence.** If the scripted site fixture diverges from the real lesson contract, update or remove the affected public claim.
- **P1 · Flutter/ingress reliability.** Deep links, browser audio and caching must pass on the supported matrix before increasing traffic.
- **P1 · Eligibility.** The previous project activity may disqualify the challenge entry. Resolve with the organizer early and keep product delivery independent.

See [acceptance criteria](ACCEPTANCE_CRITERIA.md), [architecture decisions](ARCHITECTURE_DECISIONS.md), and [Codex evidence](CODEX_EVIDENCE_PLAN.md).
