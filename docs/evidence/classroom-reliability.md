# Classroom presentation reliability

The [recovery closure record](classroom-recovery.md) updates this baseline with
30 November 2026 process-restart, subject-switching and accessibility evidence.

29 November 2026 IST. Baseline 7059c6f. Development branch
feature/classroom-presentation-reliability. Hosted acceptance remains pending.
Implementation, tests and captured evidence: commit
`54462428af46e87bb78120fb02230a40996d53b1` (`fix: coordinate classroom turns and cancel stale presentation`).

## Ownership and cancellation

Scripted questions carry increasing connection-local integer turn_id values.
The backend validates identifiers and tags turn_started, board, caption,
teaching-state and completion events. Flutter rejects other generations and
events for a completed turn. LessonSocket also rejects replaced-socket callbacks.
Legacy clients without turn IDs retain their existing protocol.

Scripted response preparation and persistence precede paced delivery. A replacement
question cancels and awaits the old delivery task before acknowledging the new
turn. That acknowledgement includes the committed board. LessonRun now refreshes
its board cache after the database transaction commits, fixing acknowledgements
that previously contained the opening snapshot.

Flutter cancels its board queue, motion and focus timers, PCM playback and avatar
output before accepting the replacement. Restoration resets queued work and
installs the authoritative snapshot. Duplicate and older board revisions are
rejected by the existing revision gate. Provider interruption also drops queued
operations, fixing the prior behavior that applied obsolete operations silently.

Already committed data survives interrupted delivery. Restoring may therefore
show a response committed before its delivery was interrupted. Uncommitted audio
cannot be restored. Received board operations apply before dependent captions,
audio and completion, retaining progressive ink. These are event-order guarantees.
Word-level and phoneme-level synchronization have not been measured.

Live Gemini responses remain provider-driven and restricted. The new generation
mechanism covers scripted questions. Real-provider late output requires separately
authorized acceptance.

## Executed checks

| Scenario | Evidence |
| --- | --- |
| Pythagoras | Rendered triangle, equations, hypotenuse emphasis, clarification and knowledge-check turns. |
| Linear functions | Rendered axes, line and slope emphasis; clarification, knowledge check, incorrect-response turns, refresh restoration and mobile screenshots. Browser WebSocket fixture independently exercises cancellation. |
| Misconception | Scripted incorrect-response scenario and rendered assessment/targeted-practice regression verifying learning evidence. |
| Returning learner | Browser sign-out/sign-in, abrupt closure, return and reconnect coverage, plus saved board and transcript equality after rendered lesson refresh. |
| Interrupted explanation | Replacement during paced delivery, rendered Explain simpler interruption, committed-snapshot assertion and component cancellation. |
| Duplicate and delayed events | Duplicate turn rejection, stale board/caption/completion injection into Flutter, component duplicate and older revision rejection. |

Backend pytest passed 120 tests with four gated skips after the board-cache fix.
Four Node bridge tests passed. Five public browser regressions passed. The existing
identity suite passed two-user isolation, adaptive practice and reconnect checks.
The final expanded Chromium run passed all four tests in 41.1 seconds, including
both rendered subjects. No uncaught page errors or browser requests to Gemini or
LiveAvatar were observed in the two rendered scenarios. This is browser network
evidence; scripted backend configuration prevents provider calls server-side.
Flutter analysis, Web build, Next.js export and TypeScript passed during this work.
The Flutter build retains its Cupertino font-family warning.

The regular Flutter Chrome runner remains blocked by SoLoud's native C++ tooling.
A temporary package copied the exact presentation, whiteboard, drawing and theme
sources and passed four tests using Flutter's test engine. Its Chrome compiler
stalled. The isolated package tests presentation components without SoLoud.

## Timing and product evidence

Opt-in /app/?teacherDiagnostics=1 marks record local monotonic timestamps and event
names. The implementation includes input, cancellation, turn-start, board receipt,
board application, frame completion, caption, speech and completion marks.
Frame completion identifies a Flutter frame, without measuring display scan-out.

Observed protocol first-board latency across loopback runs was 31.4–93.8 ms.
One rendered run measured 27–93 ms from input to turn_started, 68–329 ms to the
first applied board operation, and 344–1715 ms to the first caption in completed
turns. In the final four-worker run, eight rendered inputs measured 68–142 ms to
turn acknowledgement, 75–369 ms to the first applied board operation, and
130–443 ms to its completed Flutter frame. Six completed turns measured
350–1719 ms to their first caption. Local cancellation marks differed by 0–1 ms;
these record issuing cancellation, not physical audio silence. Protocol first-board
samples were 38.1 and 51.5 ms. Raw final marks are committed under
[evidence/classroom-reliability](classroom-reliability/pythagoras-timing.json),
with a separate [linear timeline](classroom-reliability/linear-timing.json). These small
Windows/Chrome samples vary with local load. Scripted teaching produced no audio
latency or lip-sync measurements.

Synthetic screenshots are in backend/data/classroom-reliability-screenshots,
including partial-diagram, interrupted-presentation, completed-explanation,
knowledge-check, restored-classroom and restored-classroom-mobile. The partial
diagram image shows lesson construction and does not establish a stroke fraction.
Eight selected screenshots are also committed in docs/evidence/classroom-reliability.

To reproduce, build the same-origin app using [getting started](../getting-started.md), start
`python -m front_door --identity-fixture` from backend, and run `npm test -- identity.spec.ts`
from web with `LESSA_TEST_IDENTITY=true`. Set `LESSA_SCREENSHOT_DIR` to an existing
artifact directory to retain screenshots and JSON marks. This execution used an
isolated copy of the fixture and test configuration on loopback port 18769 to leave
the existing 18765 process undisturbed. Select Mathematics, start a scripted lesson,
ask for an explanation, press Explain simpler during drawing, ask Test my
understanding, answer 1, and refresh to demonstrate the tested path.

## Accessibility and voice boundaries

Browser interaction uses Flutter semantics for keyboard input, the Whiteboard
heading, triangle descriptions, equation alternatives and teacher actions.
Desktop and 390-pixel mobile layout and reduced-motion preference are exercised.
Public regressions cover skip-link focus, responsive layout and static transcript.
Actual screen-reader speech, browser zoom at 200% and 400%, and full text-scaling
acceptance remain unverified. Narrator is available but has not been exercised.
Backend-restart restoration and switching subjects during a pending response were
not independently exercised in this continuation. Existing backend persistence
coverage does not substitute for these browser cases.

Microphone PCM travels through FastAPI to Gemini Live. Returned 24 kHz PCM uses
SoLoud or the active LiveAvatar bridge under existing per-turn routing. Cancellation
disposes local queued playback and interrupts the avatar. Teacher voice comes from
the persisted teacher profile. Physical microphone echo, latency and avatar lip-sync
need authorized hardware/provider tests.

Future adapters should translate input audio/text, response IDs, board tool calls,
transcripts, cancellation and completion into the existing lesson protocol.
OpenAI realtime and self-hosted speech/model components are evaluation candidates.
Cost, latency, data handling and school-age eligibility require separate evaluation.
Google's API terms restrict clients directed toward or likely accessed by under-18
users. Guardian consent alone does not change this restriction. OpenAI has separate
under-18 implementation guidance. Neither constitutes approval for this product.
[Google terms](https://aistudio.google.com/docs/terms) and
[OpenAI guidance](https://developers.openai.com/api/docs/guides/safety-checks/under-18-api-guidance).

## Lifecycle and outstanding gates

Understand covered classroom and prior evidence inspection. Build added ownership,
cancellation and snapshot repairs. Test and Review found and corrected the stale
board cache and obsolete queue behavior. Document is this record. Local automation
executed backend, component and browser suites. New hosted Ship and CI are pending.
No model identifier is asserted in this record.

Hosted runtime login, project CA, staging, delivered email, OAuth, GitHub remote
and CI remain external gates. Privacy, audience and challenge eligibility remain
open. Historical hackathon disclosures remain in the lifecycle index. This work
produced a compiled local Web build and no new release archive.
