# Lessa 2.0 acceptance criteria

Discovery proposal · 28 November 2026 IST. These are proposed gates. Baseline results belong to the prior audit. New results need a command or test ID, exact commit, environment, date, and evidence location.

## First development sprint · public preview

| ID | Check | Observable pass condition |
| --- | --- | --- |
| P01 | Visit landing via mobile and desktop browsers | Public headings, supported subjects, product preview entry, Sign in, Create account, and valid trust links are reachable. With scripts disabled, the main description, workflow and transcript remain readable. Prototype account links are clearly disclosed in internal preview builds. A public release requires working account links and approved legal pages. |
| P02 | Run preview with browser network and permission recording | A user without an account can see a question, board, explanation, follow-up, and adaptive recommendation. During playback, there are zero calls to auth, lesson APIs, or AI/video provider endpoints, zero microphone requests, and zero WebSocket connections. |
| P03 | Play, pause, replay, answer, and step | Pause freezes board, captions, and narration. Resume continues from the same point. Replay resets answer, narration and board deterministically. Automated fixture tests assert the separate recommendation for correct and incorrect answers. |
| P04 | Emulate reduced motion and blocked autoplay | Reduced motion prevents autoplay and disables progressive motion. Manual steps and text remain available. Optional sound only begins after a user gesture, and blocked sound leaves captions and controls usable. Backgrounding pauses playback. |
| P05 | Inspect page structure and interaction at 320, 768 and 1440 CSS px | Zero unintended horizontal page overflow. Automated accessibility scan yields zero serious or critical findings on agreed routes. Manual keyboard, focus order, zoom and screen-reader checks cover preview, navigation and entry points. |
| P06 | Validate Sprint 1 scope and evidence | A clear architecture review and preview fixture tests link to the candidate commit. The existing backend and client remain unchanged unless separately approved. CI reports observed status and scoped blockers. |

## Account and onboarding gates

| ID | Check | Observable pass condition |
| --- | --- | --- |
| A01 | Email signup, login, verification and password recovery | An eligible verified account reaches onboarding. Pending and expired states guide resend/recovery. Replay and invalid redirects fail safely. Unverified email and reset responses reveal no extra account existence information. |
| A02 | Google login and session lifecycle | A permitted callback reaches the correct account. Cancellation is recoverable and mismatched account identities require an explicit safe resolution. Sign-out clears the web session and denies subsequent API and lesson access. Active sockets are terminated within the documented revocation interval. |
| A03 | Eligibility and consent | Every unsupported age/region and incomplete applicable consent state fails closed in UI and API. No learner profile, classroom persistence, or microphone session becomes available before eligibility allows it. Synthetic cases cover missing and adult, minor and guardian states as applicable. Provider eligibility is tested independently of consent. Gemini API remains disabled for a product directed to or likely accessed by under-18s unless a separately approved provider arrangement permits that audience. |
| A04 | First run and preference edits | Required fields are minimal. Optional fields can be skipped and edited later. Refresh resumes a saved onboarding step. Fresh accounts show no invented learning statistics. Returning accounts see their own preferences and evidence. |
| A05 | Isolation across API and sockets | With synthetic learners A and B, requests to B's classes, board, assessments and progress using A's credentials disclose no B data. Wrong origin, expired or reused ticket, wrong thread, revoked session and unauthorized teacher-role attempts fail. Test both empty and populated B data. |
| A06 | Delete and recover cleanly | Recent authentication gates deletion. Requested deletion disables access and ends active sockets. Application jobs, provider actions, history cleanup and any approved retention windows are recorded and retry safely. Account creation after deletion has no access to the deleted learner's history. |

## Learning gates

| ID | Check | Observable pass condition |
| --- | --- | --- |
| L01 | Launch an open subject class and a curriculum-based class | Open questions require no chapter. Supported Mathematics chapter and concept routes resolve and display their context. Unsupported curriculum entries are clearly labeled. Navigation exposes all seven planned destinations. |
| L02 | Rehearse standalone Chrome voice and text | Authorized voice uses the expected microphone and speaker, displays captions, and draws and highlights a traceable board element. Interruption stops stale audio. Mic denial and provider or quota failure offer a typed alternative on the same lesson. End class stops media capture. Log measured latency and interruptions against thresholds approved before pilot. |
| L03 | Score a known diagnostic and a formative response | A curated misconception changes the evidenced next recommendation. Formative or ambiguous output is distinguished from independently scored answers. Due review and progress derive from the recorded activity. Replayed submissions do not inflate mastery or create duplicate schedules. |
| L04 | End, refresh, restart API, and reopen | Board and transcript match the last committed revision. A forced disconnect shows a recovery state. Resume preserves committed content and rejects stale duplicate revisions. A fresh class starts with an independent board. |
| L05 | Verify controlled operations | Auth policy, one active lesson per thread, quotas, duration, storage, and provider fallback hold under synthetic concurrent sessions. Optional avatar remains behind tested availability and consent controls. |

## Release gates

A candidate release also requires a clean-source setup rehearsal, protected production configuration, fresh isolated test data, a redacted history and artifact scan, a rollback rehearsal with staging data, and an approved privacy notice. The public experience may ship before registration only when its scope and availability are accurate. Broad account access and minors access each require their own launch criteria. Record all eight lifecycle stages, actual test outcomes, exact commit and build provenance, and unresolved challenge eligibility. [Security plan](SECURITY_AND_PRIVACY_PLAN.md) · [Evidence plan](CODEX_EVIDENCE_PLAN.md)
