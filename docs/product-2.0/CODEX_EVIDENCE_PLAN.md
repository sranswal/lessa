# Codex lifecycle evidence plan

## Submission evidence index

Updated 2 December 2026 IST. This is the proposed **Codex Evidence Pack Link**
target after approved publication. [Readiness and eligibility disclosure](../PUBLIC_READINESS.md)
take precedence over historical release claims. Local engineering completion is
distinct from a public release, hosted CI success, and challenge eligibility.

| Stage | Concrete evidence and status |
| --- | --- |
| Understand | Imported baseline `897dfeb`, discovery `fc31884`, product requirements/ADRs in this folder, and the current prior-work/history review. |
| Plan | Existing [architecture decisions](ARCHITECTURE_DECISIONS.md), [acceptance criteria](ACCEPTANCE_CRITERIA.md), and staged release/approval sequence. Proposals remain labeled as such. |
| Build | `cde2a60` front door; `ec33e8a` identity; `766a323` personalized workspace; `5446242` classroom coordination; `1049a9d` recovery; `622fbd5` evidence-informed recaps. Actual diffs are the source evidence. |
| Test | [Classroom reliability](../CLASSROOM_RELIABILITY.md), [recovery and recap acceptance](../CLASSROOM_RECOVERY.md), backend/browser/component tests, and the dated public-readiness validation record. Synthetic fixtures are not real-student outcomes. |
| Review | [Sprint 05](../SPRINT_05_EVIDENCE.md), [Sprint 06](../SPRINT_06_EVIDENCE.md), cancellation/focus/semantics findings in classroom evidence, and current history/rights/CI review. No PR or `@codex review` is claimed. |
| Document | README, AGENTS.md, [clean-clone setup](../FRONT_DOOR.md), [judge walkthrough](../../DEMO.md), notices, and this consolidated index. |
| Ship | Historical local candidate manifests are in Sprint 05/06. Current committed-source packaging and checksum preparation are local only; public repository/release URLs and owner approval remain pending. Historical hosting is not current acceptance. |
| Automate | [GitHub Actions](../../.github/workflows/front-door.yml), history scanner, reproducible packager, provider-free browser fixtures and component harness. Local commands are observed; a hosted run URL is still required. No scheduled Codex task is claimed. |

### Capabilities and models: evidence boundaries

Observed in this readiness chat: repository/history inspection, shell execution,
patch editing, Git branching/commits, official/public web search to disambiguate
the event, targeted and regression test orchestration, and local artifact creation.
The user then supplied the actual one-month challenge text and workshop date;
rules from similarly named events are not applied. No subagents, PR review,
scheduled tasks, hosted deployment or publishing were used in this readiness work.

Historical model attribution is retained with its source and uncertainty:
discovery records `gpt-6.2-sol`; the earlier audit reports `gpt-6.2-sol` and
`gpt-6.1-terra`; [Sprint 07](../SPRINT_07_EVIDENCE.md) records `gpt-6-astra` from its
session metadata. Later recovery/recap records do not establish an exact model ID.
This readiness session identifies Codex/GPT-6 but does not expose a verified exact
model variant; record it as **unavailable**, not an inferred model. Gemini runtime
configuration is a product integration, not the Codex engineering model.
Historical multi-agent work is attributed only in its original discovery record.
Computer-use inspection in recap work was blocked, not successful screen-reader
acceptance. Do not export private raw chats to fill attribution gaps.

The remainder of this file preserves the original discovery record.

Use `62f92ee` as the inspected baseline and add dated records only when work happens. Record actual date/time with timezone, source commit, environment, artifact location, observed outcome, human decision, and Codex capability or model where verifiable. Label statuses observed, historical report, proposed, blocked, or unavailable.

Discovery on 28 November 2026 IST used `gpt-6.2-sol` as recorded in the lead Codex chat metadata. The team used repository reads, official-source web research, delegated research and documentation, and local document editing and verification. No application test, release, hosted migration, or CI run was performed in discovery.

| Stage | Evidence to retain | Discovery status |
| --- | --- | --- |
| Understand | Dated user requirements, repository inventory, product scope and audience constraints, original excerpts with consent and redaction. | Requirements and baseline inspection are available. Product spec and journeys are discovery artifacts. |
| Plan | Accepted ADRs, alternatives, risk register, migration/release sequence, scope cuts and acceptance IDs. | Proposed documents. Architecture and provisioning approvals remain pending. |
| Build | Actual Git commits, reviewed diffs, issue references and relevant authored changes. | Discovery documents only for this sprint. Earlier commits remain historical. |
| Test | Exact command, tool/runtime versions, SHA, dataset, observed result, unsafe or unavailable checks, artifact IDs. | Prior audit reported 96 backend passes, four bridge passes and clean Dart analysis at this baseline. It could not run Flutter browser widgets or current live acceptance. These were not rerun for discovery. |
| Review | Reviewer, findings, disposition, fixed commit, residual risk and evidence of recheck. | Cross-document and repository-scope review belong to discovery. Release/security review is future work. |
| Document | Setup runbook, ADR acceptance, privacy and migration instructions, reviewed public claims and operating limits. | Ten discovery documents are the current artifacts. |
| Ship | Approved release SHA/digest, URL or distribution instructions, CI/artifact links, browser smoke, rollout and rollback logs. | No current release verification in discovery. Historical deployment to `try-lessa.vercel.app` is a historical record only. |
| Automate | Workflow or reusable check, why it exists, trigger, positive run link, report artifact and response to failure. | No workflow was added or executed. Begin with offline tests and release hygiene in Sprint 1. |

## Evidence record

Use one record per meaningful work item in future `docs/evidence/`. Include stage, issue/decision ID, engineer or reviewer, UTC or explicit local offset, SHA, exact environment and command when relevant, observed versus planned result, link to a redacted artifact, open limitations, and follow-up. Link a private local chat by title/ID internally. Export only reviewed excerpts for public use. Capture tool and model from metadata when present, record unknown otherwise. Separate application model configuration from the Codex model used for engineering. Do not copy credentials, student records, transcripts, private prompts or raw command dumps into public evidence.

## Implementation evidence

- [Sprint 01 front door](../FRONT_DOOR_EVIDENCE.md)
- [Sprint 02 identity](../SPRINT_02_EVIDENCE.md) and [Sprint 02.2 acceptance](../IDENTITY_ACCEPTANCE_02_2.md)
- [Sprint 03 personalized learning](../SPRINT_03_EVIDENCE.md)
- [Sprint 04 learning continuity and pilot readiness](../SPRINT_04_EVIDENCE.md)
- [Sprint 05 controlled pilot and release engineering](../SPRINT_05_EVIDENCE.md)
- [Sprint 06 staging rehearsal and release integrity](../SPRINT_06_EVIDENCE.md)
- [Classroom presentation reliability](../CLASSROOM_RELIABILITY.md)
- [Classroom recovery and accessibility acceptance](../CLASSROOM_RECOVERY.md)

## Genuine history and challenge eligibility

The local history begins with an imported baseline `897dfeb`. `bff304f` adds the local Git workflow. `0f9ddfe` and `62f92ee` contain subsequent teaching and Studio implementation. Prior audit records show accessible Codex chats using `gpt-6.2-sol` and one also using `gpt-6.1-terra`. Those records support selected historical shell, editing, browser inspection, testing and troubleshooting evidence. They do not retroactively establish recent release success or challenge eligibility.

Earlier chats report a prior hackathon submission and hosted deployment. Keep earlier docs and commits, disclose the baseline and previously submitted scope, and seek organizer clarification on applicable challenge dates and reuse. Record the answer with its source. Keep challenge-specific submission claims separate from product decisions. No rewriting dates or importing mock events as evidence. [OpenAI Codex workflow guidance](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex)

See [roadmap](PRODUCT_ROADMAP.md) and [acceptance criteria](ACCEPTANCE_CRITERIA.md).
