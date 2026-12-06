# Historical Codex discovery evidence plan

Current submission: [Codex pack](../../codex/README.md).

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

- [Sprint 01 front door](../sprints/front-door-evidence.md)
- [Sprint 02 identity](../sprints/sprint-02-evidence.md) and [Sprint 02.2 acceptance](../sprints/identity-acceptance-02-2.md)
- [Sprint 03 personalized learning](../sprints/sprint-03-evidence.md)
- [Sprint 04 learning continuity and pilot readiness](../sprints/sprint-04-evidence.md)
- [Sprint 05 controlled pilot and release engineering](../sprints/sprint-05-evidence.md)
- [Sprint 06 staging rehearsal and release integrity](../sprints/sprint-06-evidence.md)
- [Classroom presentation reliability](../../evidence/classroom-reliability.md)
- [Classroom recovery and accessibility acceptance](../../evidence/classroom-recovery.md)

## Genuine history and challenge eligibility

The local history begins with an imported baseline `897dfeb`. `bff304f` adds the local Git workflow. `0f9ddfe` and `62f92ee` contain subsequent teaching and Studio implementation. Prior audit records show accessible Codex chats using `gpt-6.2-sol` and one also using `gpt-6.1-terra`. Those records support selected historical shell, editing, browser inspection, testing and troubleshooting evidence. They do not retroactively establish recent release success or challenge eligibility.

Earlier chats report a prior hackathon submission and hosted deployment. Keep earlier docs and commits, disclose the baseline and previously submitted scope, and seek organizer clarification on applicable challenge dates and reuse. Record the answer with its source. Keep challenge-specific submission claims separate from product decisions. No rewriting dates or importing mock events as evidence. [OpenAI Codex workflow guidance](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex)

See [roadmap](product-roadmap.md) and [acceptance criteria](acceptance-criteria.md).
