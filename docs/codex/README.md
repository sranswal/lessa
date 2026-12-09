# Codex evidence pack - Lessa

## Submission evidence index

Updated 9 December 2026 IST for **Build with Codex: One-Month Challenge**.
Use this page's commit-pinned public GitHub URL as the **Codex Evidence Pack Link**
when submitting. [Readiness and eligibility disclosure](../submission/readiness.md)
take precedence over historical release claims. Local engineering completion is
distinct from a public release, hosted CI success, and challenge eligibility.

| Stage | Concrete evidence and status |
| --- | --- |
| Understand | Imported baseline `897dfeb`, discovery `fc31884`, [product requirements](../archive/discovery/lessa-product-spec.md) and ADRs, and the current prior-work/history review. |
| Plan | Existing [architecture decisions](../archive/discovery/architecture-decisions.md), [acceptance criteria](../archive/discovery/acceptance-criteria.md), and staged release/approval sequence. Proposals remain labeled as such. |
| Build | `cde2a60` front door; `ec33e8a` identity; `766a323` personalized workspace; `5446242` classroom coordination; `1049a9d` recovery; `622fbd5` evidence-informed recaps. Actual diffs are the source evidence. |
| Test | [Classroom reliability](../evidence/classroom-reliability.md), [recovery and recap acceptance](../evidence/classroom-recovery.md), backend/browser/component tests, and the dated public-readiness validation record. Synthetic fixtures are not real-student outcomes. |
| Review | [Sprint 05](../archive/sprints/sprint-05-evidence.md), [Sprint 06](../archive/sprints/sprint-06-evidence.md), cancellation/focus/semantics findings in classroom evidence, and current history/rights/CI review. No PR or `@codex review` is claimed. |
| Document | README, AGENTS.md, [clean-clone setup](../getting-started.md), [judge walkthrough](../guides/demo.md), notices, and this consolidated index. |
| Ship | [Public source](https://github.com/sranswal/lessa), tested CI ZIP/checksum artifacts and the [hosted app](https://try-lessa.onrender.com/) are available. Homepage, sample-lesson interaction and login form checked on 9 December. Signed-in classroom acceptance remains a manual check. |
| Automate | [GitHub Actions](../../.github/workflows/front-door.yml), history scanner, reproducible packager, provider-free browser fixtures and component harness. [Hosted run 47860016712](https://github.com/sranswal/lessa/actions/runs/47860016712) passed. No scheduled Codex task is claimed. |

### Capabilities and models: evidence boundaries

Observed in this readiness chat: repository/history inspection, shell execution,
patch editing, Git branching/commits, official/public web search to disambiguate
the event, targeted and regression test orchestration, and local artifact creation.
The user then supplied the actual one-month challenge text and workshop date;
rules from similarly named events are not applied. No subagents, PR review,
scheduled tasks or hosted deployment were used in this readiness work. CI fixes
were pushed to the public repository on 7 December 2026 and verified in Actions.

Historical model attribution is retained with its source and uncertainty:
discovery records `gpt-6.2-sol`; the earlier audit reports `gpt-6.2-sol` and
`gpt-6.1-terra`; [Sprint 07](../archive/sprints/sprint-07-evidence.md) records `gpt-6-astra` from its
session metadata. Later recovery/recap records do not establish an exact model ID.
This readiness session identifies Codex/GPT-6 but does not expose a verified exact
model variant; record it as **unavailable**, not an inferred model. Gemini runtime
configuration is a product integration, not the Codex engineering model.
Historical multi-agent work is attributed only in the [original discovery record](../archive/discovery/codex-evidence-plan.md).
Computer-use inspection in recap work was blocked, not successful screen-reader
acceptance. Do not export private raw chats to fill attribution gaps.

## Recorded verification

**Hosted verification:** [full GitHub Actions run, 7 December 2026](https://github.com/sranswal/lessa/actions/runs/47860016712)
passed on `main` at `beb36381858fa2054f560225c1d6cccecb07e464`, including all
browser suites, PostgreSQL/TLS checks and release ZIP/checksum artifact upload.
See [the current validation record](../submission/readiness.md). The older local
results below retain their original dates and scope.

Final runtime regression on **2 December 2026**, implementation commit
`a6b825308de4f5099f67ceda7b32952152deb8eb`:

| Check | Observed local result |
| --- | --- |
| Backend | 125 passed, 4 gated skips |
| Browser acceptance | 16 passed: 5 public, 4 identity, 7 recovery |
| Pure Flutter components | 22 passed |
| JavaScript media bridge | 4 passed |
| Static checks/builds | TypeScript, Next build, Flutter analysis and web build passed |

See [dated validation](../submission/readiness.md) for environment and limitations.
These are local results, not hosted Actions. Native screen-reader, physical
microphone and platform zoom acceptance remain unverified. Synthetic screenshots
show classroom state, not educational outcomes. This documentation refresh does
not claim a new runtime regression.

## Ship and automate

[Release instructions](../submission/release-notes.md) cover source/prebuilt ZIPs,
commit manifests and SHA-256 checksums. Rebuild from the final committed source;
the 2 December archives predate this documentation. The [workflow](../../.github/workflows/front-door.yml)
runs on push, pull request and manual dispatch. The [public repository](https://github.com/sranswal/lessa)
and successful hosted run are available. The [hosted app](https://try-lessa.onrender.com/)
provides the live submission URL. Browser checks on 9 December confirmed the
homepage, interactive sample-lesson navigation and available login form.
This does not establish signed-in classroom, email callback or live-voice acceptance.
A GitHub Release is optional for the supplied live-URL-or-runnable-release requirement.

## Submission form

| Field | Value |
| --- | --- |
| Project Title | Lessa - evidence-informed visual classroom |
| GitHub Repository Link | [sranswal/lessa](https://github.com/sranswal/lessa) |
| Codex Evidence Pack Link | [Evidence pack](https://github.com/sranswal/lessa/blob/main/docs/codex/README.md) (use the GitHub permalink at the submitted commit) |
| Live Project URL / Runnable Release Link | [Lessa hosted app](https://try-lessa.onrender.com/) |

The owner confirmed personal and project eligibility on **6 December 2026**.
This is owner confirmation, not an independent organizer ruling. The supplied
workshop date is 15 November. Preserve the imported baseline and earlier work
in [readiness](../submission/readiness.md); do not rewrite history or dates.
The owner selected [Apache-2.0](../../LICENSE) for original code and documentation
on 6 December 2026. Asset publication rights remain a separate review.

## Maintaining this pack

This is the single submission entry point. Link dated outcomes to commits and
existing evidence, and mark unknown model IDs unavailable. Keep raw chats,
credentials and private learner records out of Git. The [archive](../archive/README.md)
preserves original sprint/discovery records, separating proposals from observed
implementation.
