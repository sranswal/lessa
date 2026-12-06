# Lessa

**An evidence-informed visual classroom, built with Codex.** The local demo is
silent and provider-free: diagnose a misconception, practice, restore the saved
whiteboard, and resume with a recap grounded in recorded learning evidence.

| Start here | What it provides |
| --- | --- |
| [Clean-clone setup](docs/FRONT_DOOR.md#start-locally) | Windows/Linux prerequisites and an isolated local demo |
| [Judge walkthrough](DEMO.md#current-provider-free-judge-walkthrough) | A walkthrough without API keys or a deployed service |
| [Codex evidence pack](docs/product-2.0/CODEX_EVIDENCE_PLAN.md#submission-evidence-index) | All eight lifecycle stages, dated evidence and model attribution limits |
| [Publication readiness and disclosure](docs/PUBLIC_READINESS.md) | Prior work, asset/license gates, release verification and publication steps |

On 6 December 2026 the owner confirmed their and the project's challenge
eligibility and authorized committing and deploying Lessa. Deployment still needs
a verified hosting target and configuration; GitHub publication and project
licensing remain separate pending actions. This project has prior work; its
history is preserved. No project
license has been granted yet; see [third-party notices](THIRD_PARTY_NOTICES.md).
The source release is runnable after the documented build; it is not a hosted
service or a prebuilt installer.

For the Lessa 2.0 public site, scripted preview, and local Flutter entry, see the [Front Door setup guide](docs/FRONT_DOOR.md).

For individual accounts and the isolated identity fixture, see the [authentication guide](docs/AUTHENTICATION.md).

The current managed infrastructure uses [Supabase Auth and private Supabase PostgreSQL](DEPLOYMENT.md). The [consolidation record](docs/SUPABASE_CONSOLIDATION.md) covers the previous dual-provider design and verification.

**Lessa, where learning comes alive.**

See [Product vision](PRODUCT_VISION.md) for the implemented platform, the
embodied teacher milestone, and the longer-term roadmap.

## Try the digital teacher

For the scripted classroom, use the isolated local setup below with
`DEMO_MODE=true`. Open a Pythagorean theorem class and choose **Start scripted
demo**, **Teach the Pythagorean theorem**, then **Ask about the hypotenuse**.
The silent demo shows the lesson status, diagram, highlight and captions.
**End Class** saves the session and
returns to the workspace. Reopen the class to see the saved transcript and
board.

For Live, use `DEMO_MODE=false` with an authorized Gemini key. Choose
**Start voice lesson** for audio-only Gemini, **Start Chat Mode** for text,
or **Start with teacher video** with a configured LiveAvatar Lite account.
See the [digital teacher guide](DIGITAL_TEACHER.md) for setup, the provider
comparison, and standalone Chrome acceptance steps.

Lessa is a voice-first exam-prep tutor that remembers what a student has demonstrated across visits. Students diagnose gaps, work through visual explanations, practice at an appropriate difficulty, and return to the same conversation and board. The workspace includes a Mathematics prerequisite graph, scheduled reviews, and teacher insights drawn from the seeded student's actual evidence.

**Innovation.** Lessa changes what it teaches when the learner reveals a misconception. Gemini Live handles conversation, visuals, and proposed question variants. FastAPI validates tool actions, independently checks answers, and uses recorded evidence to update mastery estimates and choose the next teaching objective.

```text
Flutter Web → FastAPI ↔ Gemini Live
                  ↓
        Validated board and assessment tools
                  ↓
        SQLite learner evidence → adaptive teaching decisions
```

The [release guide](DEMO.md) covers the three-minute script, physical-audio rehearsal, and submission checks.

## Product tour

Ananya's demo tour opens once after every fresh successful sign-in and waits for the dashboard to load. Skip it or finish to continue. An authenticated refresh and a return from a lesson preserve the signed-in session without opening the tour. Open **Profile → Take a Tour** to replay it.

See [Deployment assessment](DEPLOYMENT.md) for isolated public demo hosting, persistence, origin settings, and Live usage controls.

## Run in Chrome

For a repeatable rehearsal, use a fresh PowerShell window. This provisions the same student identity in a separate SQLite file.

```powershell
Set-Location backend # from the repository root
# Run these two setup commands once if the environment is missing.
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LESSA_DB_PATH = Join-Path $PWD "data\rehearsal-$([guid]::NewGuid()).sqlite3"
$env:LESSA_DEMO_PASSWORD = Read-Host 'Set a rehearsal password (at least 8 characters)' -MaskInput
$env:LESSA_ALLOW_LEGACY_WS = 'false'
$env:DEMO_MODE = 'true'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 18765
```

Sign in as `ananya.sharma@lessa.demo` with the rehearsal password. Reopen a rehearsal by using its same SQLite file and password. To return to normal student data, stop the rehearsal server, close its PowerShell window, and start the normal backend in a fresh window with the original database path and credentials. Sign out or use a separate Chrome profile when switching databases.

Voice lessons use Gemini Live. Set `DEMO_MODE=false` and provide `GEMINI_API_KEY` and optionally `GEMINI_MODEL` in `backend/.env` or the project-root `.env`. FastAPI checks `backend/.env` first, and process environment variables take precedence. The default model is `gemini-3.8-live`. Keep the key in the backend environment. Set `DEMO_MODE=true` for the scripted text classroom.

In another PowerShell window, from the project directory:

```powershell
Set-Location flutter_client # from the repository root in the second terminal
flutter pub get
flutter run -d chrome --web-hostname=127.0.0.1 --web-port=8769 --dart-define=LESSA_WS_URL=ws://127.0.0.1:18765/ws/lesson
```

Open the loopback page in **standalone Google Chrome**. Use a different frontend port if the built preview is already running. For a static preview, use `flutter build web --no-web-resources-cdn` with the same `--dart-define` and serve `build/web` on localhost. Keep both processes on loopback for local testing.

## Check the voice class

Open a topic, click **Start voice lesson**, and allow Chrome to use the microphone. Wait for **Listening**, then ask a question out loud. In Linear functions, ask “Draw the graph of x equals y and explain the slope.” Use **End Lesson** to release the microphone and return to Overview. **Continue lesson** restores the previous conversation and board before starting a new Live connection.


## Show the learner model

1. On Overview, use **Start diagnostic** for the six-question Mathematics baseline. Use **Live diagnostic** to open a spoken check on a tracked Mathematics topic.
2. In a voice lesson, ask Lessa to quiz you or select **Check my understanding**. Answer aloud and explain why. A matched curriculum question updates that concept when Lessa's grading agrees with the backend rubric. Open-ended questions can guide the lesson without inventing a mastery score.
3. Use **Concept graph** in the main navigation to see the tracked prerequisites, concept estimates, and practice entry points.
4. Open **Try adaptive practice** and **Spaced reviews** to show the next question and review dates from existing evidence.
5. Open **Teacher insights** to see actual assessment results and unresolved gaps. The seeded workspace has one enrolled learner. The view currently scopes evidence to that learner, including when it shows a concept average.

## Student workspace and data

SQLite defaults to `backend/data/lessa.sqlite3` and enables foreign keys and WAL. Set `LESSA_DB_PATH` to use a different file. Startup creates missing tables and seeds the catalog, singleton profile, and enrollments without resetting existing rows. Lessons store thread ownership, runs, messages, structured check attempts, compact context, summaries, and revisioned board events. Profile activity and performance come from saved rows.

The REST endpoints are `POST /api/demo/sign-in`, `GET /api/me`, `DELETE /api/me/session`, `GET /api/catalog`, `GET|POST /api/threads`, `GET /api/threads/{id}`, `GET /api/threads/{id}/board`, and `POST /api/threads/{id}/runs/{run_id}/complete`. Optional `subject` filters the thread list. The completion endpoint is idempotent for closed runs. The normal UI completes a run with `end_lesson` and waits for `lesson_ended`.

REST uses a bearer token. Chrome keeps the token in local storage across refresh. The browser supplies it as an offered WebSocket subprotocol alongside `lessa.v1`. The backend selects only `lessa.v1`, checks the token and thread ownership, and stores only a token digest. Keep this local demo on loopback. Local storage is readable by code on the same origin, and proxies must avoid logging handshake headers. This demo has no production rate limiting or password recovery. Use one backend worker. `LESSA_ALLOW_LEGACY_WS=false` disables the older anonymous ephemeral protocol. That legacy protocol has no access to student records.

Continuation opens a fresh Gemini connection. Its instructions include up to six short recent messages, a bounded set of validated teaching observations and checks, and restored board IDs. The previous active question is not reinstated. The server stores validated whiteboard events in revision order and compacts events before the latest clear. When opening a thread the client replays these events. At socket readiness the server sends its authoritative board baseline, and both sides advance from the saved revision. Switching from Live to a scripted Demo may require the script to rebuild its diagram if the restored board lacks the script's expected IDs.

The tracked `flutter_client/assets/lessa-logo.png` is used on sign-in, navigation, loading, and the lesson header; clean setup needs no sibling logo file. Flutter launcher/browser resources are under `flutter_client/web/`. Pitch PDFs and PowerPoint files are not part of the source release. Subjects use Flutter icons, and the profile uses initials from SQLite. Publication rights remain subject to the owner review in `THIRD_PARTY_NOTICES.md`.

## Adaptive Mathematics

Open **Subjects → Mathematics → Start diagnostic**. Six answer fields accept a short explanation alongside the answer. Try choosing AB for the hypotenuse in triangle ABC with a right angle at B and writing “It looks the longest.” Complete the other questions, open the recommended lesson, start the voice lesson, and ask Lessa to teach the recommended next step. If prompted about triangle PQR, answer “QR because it is opposite the right angle.” The lesson shows the change in recommendation and mastery. End the lesson, inspect the graph and reviews, and reopen the same thread after refresh. **Teacher insights** summarizes the authenticated workspace's single learner.

Startup adds tables for concepts, prerequisite edges, assessment sessions, learner attempts, mastery, review schedules, and review history. It preserves existing rows and imports legacy checks only when their exact question matches the approved bank and deterministic grading agrees with the recorded outcome. Unmapped and ambiguous checks remain available in the original lesson history. Updates use unique source keys for diagnostic, practice, review, and lesson attempts.

Mastery is a recency- and difficulty-weighted estimate with a prior of 55 at weight 2. A supported, unverified, or conflicted correct answer contributes a target of 100, 85, or 60. A wrong answer contributes 5 or 35 for a recognized arithmetic slip. Unclear answers remain auditable and contribute no mastery or review score. Each older scored attempt gets a factor of 0.9 per step, capped at 30 steps, multiplied by 0.8 plus 0.2 times the difficulty. The estimate is capped below 80 until at least three correct answers spanning at least two questions. Below 50 needs reinforcement. Confidence reflects the count of scored evidence. This is a demonstration heuristic with a small question bank and limited deterministic language patterns.

The engine prioritizes weak prerequisites, unresolved misconceptions, due review, simpler practice, and progression when stronger evidence supports it. A confirmed answer with supported reasoning can mark an earlier misconception on the same concept resolved. Gemini receives the learning goal, the decision and its reason, prerequisite evidence, and a small sample of recent concept evidence. Gemini may suggest a misconception for an incorrect answer using a validated category and a verbatim supporting excerpt. Approved bank questions and independently validated variants contribute evidence. Free-form tutor-generated conversation checks remain formative.

**Try adaptive practice** selects a concept using learner evidence, starts with foundational questions for weak or unresolved concepts, and selects the highest available tier after a score of at least 65 with two correct attempts. In Live-enabled mode, Gemini Live proposes structured parameters for a hypotenuse or integer-slope question. FastAPI validates the parameters and claimed answer, reconstructs the wording, and saves the private rubric in SQLite. The browser receives only the public question and metadata. Demo, unsupported concepts, rejected variants, and provider failures use the calibrated bank. The provider call has an eight-second budget and sends no raw student answers.

Wrong or low-mastery attempts schedule a one-day interval. Correct attempts at mastery 50 or higher start at two days and successful reviews double the previous interval up to 30 days. Practice keeps an earlier existing due date. Dates use India Standard Time and are computed when reading the dashboard. Physics remains available for tutoring outside the Class 10 Mathematics model.

Authenticated routes: `GET /api/learner`, `GET /api/learner/teacher-insights`, `POST /api/learner/targeted-practice`, `POST /api/learner/assessments`, and `POST /api/learner/assessments/{id}/submit` or `/skip`. The teacher aggregation is scoped to the authenticated demo account and does not return raw learner responses.

## Try adaptive teaching

Choose **Beginner**, **Intermediate**, or **Advanced** before starting a lesson. Beginner is the default. **Explain simpler**, **Go deeper**, and **Test my understanding** send ordinary student requests within the same session. You can say the same requests aloud in Live mode. These requests change the approach for the current explanation while keeping the starting preference and diagram.

| Demo | Adaptive path |
| --- | --- |
| Pythagorean theorem | Ask for the theorem, then type “I don't understand.” The ladder analogy connects the existing diagonal to the right-angle corner. Answer the displayed check with “side c.” |
| Linear functions | Ask “Teach me slope,” click **Explain simpler**, then answer the displayed check with “By one.” The correction marks the run and rise on the original graph. Answer “By two,” then click **Go deeper** for the difference quotient. |
| Forces on a box | Ask about a box resting on a table. Then type “Any push must make the box move.” The diagram adds a leftward friction arrow to show how static friction can balance a small push. |

For the physical Chrome check, allow the microphone and ask to learn slope. Say “I didn't understand. Use a different example and ask me a short question.” Listen for a changed explanation, answer the actual question, and check that the graph and objective remain. Ask for more mathematical detail while the same lesson is open. If playback overlaps your speech, interrupt and confirm old audio stops. Use **End Lesson** to release the microphone.

## Check a real laptop microphone

1. Open the Flutter page in standalone Chrome on localhost or HTTPS. Click **Start voice lesson** and choose **Allow** when Chrome asks to use the microphone.
2. Wait for **Listening** and **Mute microphone**. Say “Explain the Pythagorean theorem,” then pause briefly. Leave the microphone open. Check that your words appear, Lessa speaks through the selected output, and the board shows the triangle and equation.
3. Ask “Why is the hypotenuse always the longest side?” Confirm that Lessa answers aloud and highlights the existing triangle without starting a new lesson.
4. While Lessa is still speaking, say “Wait, can you give me a simpler example?” Confirm stale speech cuts off, your new question gets an answer, and the diagram stays usable.
5. Click **Mute microphone** and confirm Chrome stops capturing. Re-enable it, ask one last question, and click **End Lesson** during the answer. Confirm audio stops, Chrome releases the microphone, and a new lesson starts with an empty board.
6. To check failure recovery, block the microphone in Chrome site settings, reload, and start Live. The error should give you a recovery path and typed questions should still work. Restore permission and click **Enable microphone**. To check a network failure, stop FastAPI during a lesson, restart it, and use **Retry voice lesson**.

The browser uses the selected Chrome microphone and OS output. Chrome site settings can restore permission or switch input. Browser and hardware echo cancellation vary. A WebSocket failure ends the provider session, so Retry starts a fresh lesson.

## Protocol and audio

The existing `/ws/lesson` endpoint accepts `mode=demo|live|auto` and an optional `topic`. `auto` preserves the behavior of older clients and uses the backend's `DEMO_MODE` default. The server sends its ready event only after the selected session opens.

### Teaching state

The Flutter client passes `level=beginner|intermediate|advanced` in the WebSocket URL. Clients that omit it start at Beginner and retain the older message stream. Opted-in clients receive version 1 `teaching_state` snapshots with topic, starting level, objective, strategy, pending question, and the latest answer-level assessment when available.

FastAPI keeps one in-memory teaching record per connection and releases it when the connection closes. Bounded recent observations, concepts, explicit confusion, comprehension checks, and assessment outcomes supplement Gemini's ongoing conversation. Gemini's `update_teaching_state` tool validates strategy names, live board references, and whether a new observed response exists before accepting an assessment. Demo uses the same record and board renderer. An assessment describes the response to one check.

When a check supplies an expected number, FastAPI rejects contradictory assessments of a directly parseable answer such as “by one.” Gemini evaluates open-ended responses in context. For explicit simpler, deeper, and comprehension requests, the Live bridge rejects board clears and asks Gemini to update or highlight existing elements. Students can still explicitly clear the board or switch topics.

- Client events include `user_text`, `audio_chunk`, `audio_end`, and `ping`.
- Server events include `connected`, `whiteboard`, `audio_out`, transcript fragments, `thinking` when the provider marks input transcription finished, `interrupted`, `turn_complete`, `error`, and `pong`.
- Chrome capture uses the web implementation of `record`, which requests mono PCM16 and resamples to 16 kHz. FastAPI relays raw PCM over Gemini Live and forwards 24 kHz PCM output. SoLoud uses a bounded sequential playback queue and clears active and queued audio on interruption and teardown. [Gemini Live audio capabilities](https://aistudio.google.com/docs/live-api/capabilities) · [Chrome autoplay policy](https://developer.chrome.com/blog/autoplay)
- Whiteboard events retain `type: "whiteboard"` and `version: 1`. Stable `id` values are optional for legacy commands. Adding an item with an existing ID and the same kind updates it in place. `highlight` can target a triangle ID, and `emphasis` toggles emphasis for any existing ID. `clear` clears item state. Grouped tool results are validated before relay, then drawn in order across frames. [Gemini Live tools](https://aistudio.google.com/docs/live-api/tools)
- Board steps follow tool events and are spaced for visibility. Speech buffers and board steps have independent timing.

FastAPI logs connection, session, audio stream, tool validation, and interruption activity. Flutter debug logs report capture and playback lifecycle events. Logs omit raw audio, transcript text, and keys.

### Composing a diagram

Gemini's `apply_board_operations` tool accepts ordered batches of 1–16 commands. The server checks the entire batch before committing it. It keeps up to 64 addressable elements for new operations and remembers the last 128 tool-call results per session so a provider retry cannot redraw the same batch within that window.

```json
{"operations":[
  {"op":"create","id":"axes","kind":"axes"},
  {"op":"create","id":"rule","kind":"linear_plot","slope":2,"intercept":1,"color":"teal"},
  {"op":"create","id":"intercept","kind":"circle","x":0,"y":1,"radius":0.14},
  {"op":"highlight","id":"intercept"}
]}
```

`create` requires a fresh ID. `update` replaces all primitive properties for an existing ID and preserves its kind, layer order, and emphasis. `remove` deletes an existing ID. `highlight` accepts an optional `enabled` boolean. `clear` takes no additional properties and removes all items. The backend emits ordinary `draw`, `remove`, `emphasis`, or `clear` events in order. Flutter ignores repeated or older revisions within a session and still accepts events from older servers that omit a revision.

| Primitive | Properties |
| --- | --- |
| Line, arrow | `x`, `y`, `x2`, `y2` |
| Rectangle | Lower-left `x`, `y`, positive `width`, `height` |
| Circle | Center `x`, `y`, positive `radius` |
| Polygon | Flat `points` array of three to twelve distinct x/y pairs |
| Label, math | `x`, `y`, and short Unicode `text` |
| Cartesian axes | No geometry fields |
| Linear plot | `slope`, `intercept` for y = slope × x + intercept |

The viewport spans x = −8 to 8 and y = −5 to 5, with equal unit scale and positive y up. Plots clip to that viewport. The renderer draws the existing labeled right triangle from the same polygon, line, and label primitives. Math uses Unicode text. The board supports affine plots and renders no arbitrary function expressions.

## Tests

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..\flutter_client
flutter analyze
flutter test
flutter build web
```

On Windows the full Flutter test command compiles the native SoLoud dependency and requires Visual Studio's Desktop development with C++ workload. Board and teaching-state tests can also run in a Flutter-only harness using `lib/whiteboard.dart`, `lib/board_drawing.dart`, `lib/teaching_state.dart`, and `test/*_test.dart`. See [SPRINT.md](SPRINT.md) for verification status.


## Controlled pilot candidate

Use the [Front Door guide](docs/FRONT_DOOR.md) for an isolated local rehearsal.
The [deployment guide](DEPLOYMENT.md) describes the same-origin release bundle,
strict pilot worker, archive checksum and approved HTTPS ingress. Run deterministic
backend checks from backend with `python -m pytest -q`. Use the documented
fixture modes to run browser tests without a real inbox or paid teaching provider.
Release and provider acceptance status is recorded in [Sprint 05 evidence](docs/SPRINT_05_EVIDENCE.md).
