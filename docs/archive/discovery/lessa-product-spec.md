# Lessa 2.0 product specification

Discovery proposal · 28 November 2026 · source baseline `62f92ee`

Sprint 02.1 consolidated identity and learner data on Supabase Auth and private Supabase PostgreSQL. Supabase Storage is reserved for future files. See the [current infrastructure decision](../sprints/supabase-consolidation.md).

Lessa helps learners ask a question naturally, see an explanation take shape, demonstrate understanding, and return to a lesson or next step informed by their own work. The first independent product release serves individual learners in a deliberately limited pilot. The intended audience includes school learners, with admission of minors gated by the privacy plan. Pilot participation and entitlement are separate from whether the public site can be visited.

The current Gemini API terms restrict API clients directed to or likely to be accessed by people under 18. This is a provider eligibility gate as well as a product privacy concern. Launch the public preview without provider calls. A closed adult pilot using Gemini still needs a terms and audience review. Any live product for minors needs a separately approved provider and data policy. [Gemini API age requirements](https://aistudio.google.com/docs/terms#age-requirements)

## Product contract

| Surface | Required experience | Boundary |
| --- | --- | --- |
| Discover | Public, responsive HTML site with home, how it works, subjects, privacy, terms, help/contact, preview, sign up and login. | Show supported capabilities and coverage plainly. Publish only approved legal copy and substantiated claims. |
| Preview | A clearly labeled scripted classroom progresses through question, response, diagram, explanation, follow-up and recommendation. | No account, microphone request, AI call or learner record. Optional recorded narration starts on explicit user action. |
| Start | Verified account, eligibility/consent gate, minimal preferences, first subject or first task. | Personal details beyond display name and eligibility necessities are optional. New profiles begin with empty learning evidence. |
| Learn | Subject-first entry, optional chapter or concept, open and saved classes, text and voice, meaningful visual operations, assessment when useful. | Voice availability depends on permission, provider and entitlement. Mathematics has curriculum-backed assessment. Other subject classrooms provide open tutoring without implied curriculum equivalence. |
| Improve | Explain why an activity is recommended, show evidence and uncertainty, offer practice and review, allow dismissal or choice. | Free-form responses and evidence thresholds remain distinguishable. No claim of scientifically validated mastery. |
| Return | Continue saved class and board, open practice, inspect progress, edit preferences or delete account. | Resume restores bounded context and durable state. |

Offer preferred teaching language, separate from interface language. Validate English and Hindi against a small reviewed tutoring set before describing either as supported in live lessons. Hinglish stays experimental until its own checks pass. Use licensed assets, avoid invented testimonials and counters, and describe provider and record handling before live use.

## Baseline and product work

| Disposition | Current source and evidence | 2.0 work |
| --- | --- | --- |
| Reuse | `backend/app/board.py`, `board_operations.py`, Flutter `whiteboard.dart` and `presentation_timeline.dart` implement structured board behavior. `teaching.py`, `learner.py`, `curriculum.py`, `question_generation.py` and their tests support teaching state, curated Math, rubric validation and review. | Preserve protocol, algorithms and regression tests. Add evidence labeling, language checks and a small tutor evaluation suite. |
| Refactor | `workspace.py` couples session validation, seeds, ownership and fixed demo roles. `main.py` owns socket and provider lifecycles. `workspace_api.dart` holds the browser token. Flutter workspaces already support subject navigation and saved classes. | Introduce account and session boundaries, scope all workspace data, move browser auth out of local storage, decouple provider lifecycles, evolve navigation and empty states. |
| Build | No public HTML product site, normal identity flow, privacy lifecycle, or independent release pipeline was present at the baseline. | Add the site and offline preview, verification/recovery and Google login, eligibility and onboarding, study plan surface, deletion workflow, CI smoke and release checks. |
| Restrict | Studio and LiveAvatar are provider-dependent and include gated auditions. Existing demo state and historical presentation assets are workspace artifacts. | Keep Studio operator-restricted and isolate synthetic demo environments. Keep teacher video optional and entitlement-gated. |

## Success signals

Measure only privacy-reviewed aggregate events such as verified start, onboarding completion, first completed lesson, resolved fallback, and return to a saved class. Record eligibility-denied and provider-failure rates without message text, raw audio, or identity attributes. Set conversion and retention targets after a pilot establishes observable baselines. Release quality gates are defined in [Acceptance criteria](acceptance-criteria.md).

## Historical decisions

[Product vision](../product-vision.md), [sprint notes](../sprints/initial-sprint.md), [demo guide](../../guides/demo.md), and [deployment assessment](../../operations/deployment.md) describe earlier work. Shared seeded sign-in, mandatory tour on fresh demo login, presentation-driven scope, and no-auth Sprint 01 constraints are superseded as **2.0 product direction**. The existing application still follows applicable baseline behavior until changed through an approved implementation. Earlier submissions and dates remain part of the development record.

See [journeys](user-journeys.md), [UI and UX](ui-ux-spec.md), [architecture](architecture-decisions.md), and [roadmap](product-roadmap.md).
