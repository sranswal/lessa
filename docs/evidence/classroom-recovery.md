# Classroom recovery and accessibility acceptance

## Saved lesson recaps — 30 November 2026

Branch `feature/learning-session-recap`. The recap is an additive version-1
field on the existing authenticated thread response. It reads bounded transcript
excerpts with source message IDs, the latest check in that thread, and the existing
topic/chapter/concept-scoped scored evidence and recommendation. It does not infer
mastery from conversation, claim an unassessed concept was learned, or invent a
teacher reply for an interrupted question. Empty conversations have no recap.
Related scored evidence is explicitly distinguished from the saved conversation.

The classroom shows a short saved excerpt, **Continue**, **Quick Recap**, and
bank-backed **Practice** when a scoped question is available before connecting.
Quick Recap is a scrollable, keyboard-dismissible dialog. Continue connects in
chat mode without generating a turn, dismisses the card, and focuses the composer
after the new frame. Practice reuses the existing assessment screen and refreshes
the recommendation on return. Existing voice/video controls remain available;
saved recaps suppress the redundant automatic voice greeting. No recap is written
to messages, no model generates it, and reconnecting cannot append recap messages.
The current classroom keeps a dismissed recap dismissed until the learner leaves.

Accessibility changes give the recap a separate level-2 heading, wrap its actions,
allow its dialog to scroll, restore composer focus, and use the stacked classroom
layout when Flutter text scaling exceeds 150%. Tests cover Tab/Enter opening,
Escape dismissal, composer focus, exposed Chromium accessibility nodes, and
640/320-pixel reflow. The isolated recap widget passes at 100%, 200%, and 400%
Flutter text scale in a 320-pixel surface. These are not native OS text-size tests.

Native inspection was attempted with the computer-use skill and a disposable
headed Chrome fixture. Window discovery worked, but inspection first returned
`unknown or expired node_repl continuation`; recovery returned
`Computer Use was not approved to use Google Chrome`. No native input was sent.
Actual 200%/400% browser zoom, OS text scaling, and screen-reader speech remain
unverified. Accessibility-tree exposure does not establish spoken output quality.

Verification uses synthetic accounts, temporary databases and blank provider keys.
Focused backend tests cover persisted evidence, interrupted replies, bounded
excerpts, repeated read equality, empty/unrelated threads and ownership rejection.
The new browser test verifies Practice entry and unchanged board, transcript and
recap after Continue. Existing crash, interruption and learner-isolation suites
remain in the full regression.

| Final check | Result |
| --- | --- |
| Full backend pytest (one full run) | 123 passed, 4 gated skips; 111.37 seconds |
| Recovery/recap browser suite | 6 passed initially; interrupted-crash case passed targeted recheck (19.4 seconds) |
| Identity/classroom browser suite | 4 passed; 57.0 seconds |
| Public/demo browser suite | 5 passed; 11.7 seconds |
| Isolated Flutter components | 18 passed; final recap semantics recheck 3 passed |
| Media bridge simulations | 4 passed |
| Flutter analysis and same-origin Web build | Passed; existing Cupertino font warning |
| Next.js production export and TypeScript | Passed |

The recovery run's interrupted case initially submitted an empty composer instead
of its second question. The shared test helper now verifies focus and the typed
value before Enter; the targeted recheck restored revision 14 and six saved
messages. Passing suites were not repeated. Focused development checks also found
and fixed merged heading semantics and focus requested before the recap-removal
frame. One premature browser recheck used the previous build; acceptance above
uses the completed final build. No native zoom or speech result is counted in
these totals.

Reproduce backend coverage with `python -m pytest -q` from `backend`; focused
coverage is `tests/test_recap.py`. The new browser case is in `recovery.spec.ts`
and runs with the existing recovery command below. Identity and public suites
used separate task-owned fixtures on ports 18771 and 18772. Integrated native
Flutter tests still require SoLoud's unavailable Visual Studio C++ compiler.
The temporary pure-Flutter harness copied unchanged `lesson_recap`,
`presentation_timeline`, `whiteboard`, `board_drawing`, `lessa_theme`, and
`teaching_state` sources and the corresponding tests (except the theme).
No deployment or publication was performed; pre-existing untracked files were
left untouched.

30 November 2026 IST. Branch `fix/classroom-recovery-edge-cases`, based on
`d16b232`. This extends [classroom reliability](classroom-reliability.md).
All accounts, databases and lesson content used for acceptance were synthetic.
Existing untracked workspace files and assets were preserved.
Verified implementation and evidence commit:
`1049a9d9a4083c96e9c7fa57e0017c4bfa78d093`
(`fix: close classroom recovery and cancellation gaps`).

## Implementation and review

- LessonSocket invalidates asynchronous connection attempts with a generation
  counter. An obsolete attempt cannot install a socket after a later close, and
  its failed handshake cannot close a replacement. Existing channel-identity
  checks reject old socket callbacks.
- Workspace actions reject repeated invocation while busy. Its initial value
  allows initialization to enter that same guard. Browser regression caught and
  corrected an initial version that blocked the first dashboard load.
- Narrow classroom headers prioritize the topic and actions over the logo.
  Teacher status text can wrap. The composer and transcript remain usable in
  the tested compact layouts.
- Gemini handling suppresses cancelled teacher transcripts, audio and board tool
  calls through the terminal packet or SDK receive-iterator boundary. Learner
  input transcription is retained. Cancelled tools receive failure results
  without mutating the board. This is simulated adapter acceptance, not actual
  Gemini transport acceptance.
- Pytest discovery targets source `tests`, excluding old extracted releases in
  `backend/data`. Browser account helpers are shared and fixture origins are
  configurable without rewriting test source.

## Process crashes and restoration

`backend/tests/recovery_server.py` is test-only, never imported by a production
launcher. The browser runner owns a subprocess and fresh OS-temp directory,
kills only that process, then restarts it against the retained SQLite database
and synthetic identity fixture. File barriers pause before/after `save_board`
or before sending completion. No HTTP crash endpoint or production mutation is
introduced. Provider credentials are blank and teaching is scripted.

Every crash scenario first saves a synthetic conversation. After restart, the
test compares the reconnect board snapshot and persisted transcript, injects
stale output on the previous socket, then submits a successful new question.

| Crash boundary | Baseline → restored revision | Saved transcript messages |
| --- | --- | --- |
| Before board commit | 6 → 6 | 2 |
| Immediately after commit | 6 → 12 | 2 |
| Before completion delivery | 6 → 12 | 4 |
| During interrupted explanation | 6 → 14 | 6 |

The after-commit case restores a committed board without fabricating the response
transcript that had not committed. Scripted responses can commit before delivery
finishes. The recovery message accurately says to reconnect for saved work and
check history before resending unfinished questions. Raw measurements and selected
screenshots are retained in `docs/evidence/classroom-recovery`.

## Subject switching and cancellation

Acceptance navigates Mathematics → Physics → Mathematics while completion is
pending, then repeats the subject round trip with double-click entry. Physics
uses Arjun Mehta's teacher group; Mathematics restores its saved board and
transcript. Injected old-socket audio, captions, board updates and completion do
not affect the new classroom. Tests require one open socket after connection and
none after leaving. The physics teacher group exists before connecting finishes,
so the socket-count assertion waits for the active composer as well.

Gemini simulations cover repeated interruption, late captions/audio/tools,
completion after cancellation, retained learner speech and fresh output after
the boundary. Four media-bridge tests cover duplicate interruption, stale avatar
completion, disposal, disconnection and a fresh renderer. The avatar correlates
its own provider events by ID; incoming PCM relies on the lesson adapter for
ownership. Gemini packets have no application generation ID here: uncorrelated
output arriving after a new provider boundary cannot be proven obsolete by this
adapter. Real-provider cancellation and physical audio silence remain separate
acceptance gates.

## Accessibility

Environment: Windows, Chrome `158.0.8127.37`, Playwright Chromium project.
Automated checks used 1280 × 720 desktop and 640/320/390 × 900 CSS-pixel viewports
at 100% browser zoom; reduced-motion preference was enabled for reflow.

- Seven Tab presses reached the composer from connected classroom controls.
  Typing and Enter submitted a question. The screenshot shows a purple focus
  border and caret. This is a targeted traversal, not every possible focus path.
- Triangle descriptions, equation alternatives and transcript text are exposed
  through Flutter semantics. Connection loss exposes visible recovery text and
  a polite announcement node. This does not prove screen-reader speech quality.
- Composer bounds remain inside all three narrow viewports; screenshots show
  wrapping controls and transcript text. Assertions wait for Flutter's replaced
  semantics nodes after resize, avoiding stale DOM references.
- Public regressions verify skip-link focus/outline, static transcript access,
  mobile navigation and reduced motion without provider calls.
- NVDA was absent from standard installation paths. Native Narrator/browser
  inspection was attempted with the computer-use skill, but Computer Use was
  stopped with Escape; no further desktop input was issued. Narrator speech,
  actual 200%/400% browser zoom, OS text scaling and comprehensive assistive
  technology acceptance remain unverified. Narrow viewport tests do not establish
  native zoom acceptance. No accessibility-conformance claim is made.

## Verification and reproduction

| Check | Observed result |
| --- | --- |
| Full backend pytest, final source | 121 passed, 4 gated skips; 85.95 seconds |
| Recovery Chromium suite | 6 passed together; 1.3 minutes |
| Identity/classroom/learner Chromium suite | 4 passed; 1.1 minutes |
| Public/demo Chromium suite | 5 passed; 14.6 seconds |
| Media bridge simulations | 4 passed |
| Isolated Flutter presentation components | 4 passed |
| Flutter analysis and same-origin Web build | Passed; existing Cupertino font warning |
| Next.js production export and TypeScript | Passed |

Run backend tests from `backend` with `.venv/Scripts/python.exe -m pytest -q`.
Run bridge tests with `node flutter_client/test/live_teacher_bridge_test.cjs`.
The isolated Flutter harness uses unchanged presentation/board/drawing/theme
sources and Flutter's test engine; integrated native tests remain limited by
SoLoud's C++ tooling. Compiled-Web browser acceptance is independent of that limit.

Build Next.js with `npm --prefix web run build`. Build Flutter using
`flutter build web --no-pub --base-href /app/ --no-web-resources-cdn --dart-define=LESSA_WS_URL=same-origin`.
Then, from `web`:

```powershell
$env:LESSA_RECOVERY_TEST='true'
$env:PLAYWRIGHT_CHROME='C:/Program Files/Google/Chrome/Application/chrome.exe'
$env:LESSA_SCREENSHOT_DIR='<existing absolute artifact directory>'
npm test -- --config recovery.config.ts
```

The recovery runner requires the Windows backend `.venv/Scripts/python.exe`, owns
port 18770, and refuses an existing healthy server there. Identity and public
suites use separate managed and demo fixtures; do not combine them against the
wrong authentication mode. `LESSA_TEST_ORIGIN` permits a separate port. Initial
wrong build/fixture selections and assertion timing failures were corrected;
only successful rechecks are counted as acceptance.

## Performance, lifecycle and remaining gates

Cancellation clears queued board steps, motions, focus/interruption timers and
the ink ticker. Audio cancellation clears its poller and buffered sources;
avatar disposal clears deadlines/keepalive and closes media. Reconnection is
learner-triggered rather than an automatic retry loop. Repeated-entry socket
counts remain bounded. No long-duration memory benchmark was performed.

Restart timings include process startup, health polling, reconnect and a new
scripted response on this machine. They are not hosted-network or live-audio
latency. Raw JSON records the browser version, boundary, revisions and timing.
The final four samples were 3985 ms before commit, 3796 ms after commit,
3798 ms before completion and 3573 ms during interruption (3.573–3.985 seconds).
The staged index and 22 reachable commits passed the repository's known-format
credential scan. This is pattern-based evidence, not a complete security audit.

Lifecycle: investigation/review found the handshake race, provider output leak
and navigation re-entry gap; implementation fixed them; reusable process and
browser tests executed; screenshots and measurements document observed results.
No model identifier is asserted. No hosted CI, public deployment or new release
archive was produced. Hosted database/CA, email/OAuth, staging, publication,
audience/privacy and challenge eligibility gates remain unchanged.
