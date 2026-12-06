# Embodied teacher milestone

The existing classroom now shows a Flutter-painted teacher alongside the
whiteboard. See [Product vision](../product-vision.md) for the architecture and
roadmap, and [README](../../../README.md) for Demo and Live walkthroughs.

- The checkout originally had no Git history. The current source is tracked in
  the local Git repository. The existing
  student database was left in place. The local preview uses a separate SQLite
  database.
- Backend baseline passed all 86 tests. Flutter analysis passed and the
  production web build succeeded. The build emitted a Cupertino icon-font
  notice. All 15 Flutter tests passed in an isolated Flutter harness using
  the project sources. The regular Windows runner requires the Visual Studio
  C++ toolchain for SoLoud's native build hook.
- The Chromium-based in-app browser verified the production build at narrow
  and desktop widths. The silent Demo showed listening and thinking, drew the
  right triangle, triggered the teacher gaze on the hypotenuse highlight, and
  answered the follow-up on the same board. Ending and reopening the class
  restored the highlighted board and transcript with the avatar idle.
- Standalone Chrome Live acceptance remains open, including audible playback,
  human microphone barge-in, mute during speech, and microphone release.
  The PCM cursor, pause and reset behavior are covered by deterministic tests.

# Build Sprint 01: The first teachable moment

## Demonstration
The student asks Lessa to explain the Pythagorean theorem. Lessa draws a labeled right triangle, writes a² + b² = c², and works through the 3-4-5 example. When the student asks why the hypotenuse is longest, Lessa highlights the existing triangle and explains the relationship to the right angle.

## Verified

- [x] Original FastAPI suite passed all five tests from a fresh copy of the ZIP.
- [x] Updated backend suite passed 12 tests, including protocol validation, ordered board events, same-session demo follow-up, malformed input, missing credentials, and interrupted response handling.
- [x] Flutter analysis and the web build succeeded. Three whiteboard tests passed in a temporary Flutter harness using the project's renderer and test files.
- [x] The Android debug APK built successfully with the emulator backend URL.
- [x] Chrome ran the typed demo over a real WebSocket. The equation rendered, the follow-up added a highlight and note without clearing the board, and reconnect opened a new session.
- [x] Real Gemini Live accepted a generated PCM speech clip over the FastAPI WebSocket, returned a student transcript and streamed audio, and produced a triangle and two equations. A typed follow-up in the same session returned audio and highlighted the existing triangle.
- [x] The Chrome app captured a generated clip through a synthetic microphone, displayed the live equation, fed streamed PCM into an active SoLoud playback voice, and received a side highlight on a follow-up in the same session.
- [x] Opening the synthetic microphone during a streamed Gemini response produced an interruption event on the existing WebSocket.
- [x] Two generated spoken questions sent through one Chrome microphone stream exercised a same-session voice follow-up. Gemini highlighted the existing triangle and streamed the answer.

## Remaining acceptance checks

- [ ] Run the APK on an Android emulator or phone and verify microphone capture and audible playback. No Android device or emulator was connected during this sprint check.
- [ ] Speak a follow-up while playback is active and check the interruption and audio-device behavior on Android.
- [ ] Record the full voice and whiteboard demo on the target device.

The tool relay and audio stream have independent timing. The available checks establish event order and same-session behavior. They do not establish word-level synchronization or exact device latency.

## Not in scope
Login, user profiles, courses, RAG, AI-generated pictures, chat saving, LMS, payments, teacher marketplace.

## Next iteration
Whiteboard protocol v2 with math coordinate system, shapes, animation, writing strokes, graph plotting, interruption-safe event timeline, better word-level transcript commits.

# Sprint 02 · Live teaching in Chrome

## Verified

- [x] The existing Flutter Web app opens with a Demo or Live selection. Starting a lesson opens one WebSocket. Ending the lesson closes it and clears the board.
- [x] The credential-free demo draws the triangle and equations in order, highlights the existing hypotenuse on follow-up, and starts again with an empty board.
- [x] Standalone Chrome sent two generated spoken questions through a synthetic microphone to real Gemini Live. The same session rendered the triangle and equation, highlighted the hypotenuse on follow-up, and fed returned PCM into SoLoud.
- [x] A Chrome barge-in smoke test observed the provider interruption, the active playback voice dropping to zero, and new streamed audio on the same session.
- [x] Chrome handled simulated microphone denial and released capture and playback when ending a lesson during streaming.
- [x] Chrome retried after a refused WebSocket connection, recovered after a session drop, and ignored injected malformed board events while applying a valid update in place.
- [x] All 20 backend tests passed. They cover provider connection failure, mode selection, rejected whiteboard arguments, item IDs, and existing Sprint 01 behavior.
- [x] Flutter analysis and the production web build passed. Four renderer and board-state tests passed in a Flutter-only harness. The full Windows Flutter test runner still requires the Visual Studio native toolchain.

## Pending

- [ ] Use a real laptop microphone and audible output in standalone Chrome. Follow the manual steps in [README.md](../../../README.md).
- [ ] Check echo cancellation and barge-in with the laptop speaker and microphone active at the same time.

Retry opens a fresh Gemini session after a lost connection. Turns within an active session preserve its context and board. Visual pacing follows tool events, and speech buffering follows the audio stream.

# Sprint 03 · General-purpose whiteboard

## Verified

- [x] The existing WebSocket protocol carries ordered, revisioned mutations. Backend tests cover strict property and coordinate validation, atomic rejection, duplicate Gemini call IDs, and create, update, remove, highlight, and clear.
- [x] The same Flutter painter rendered the labeled right triangle, the positive and negative lines through (0, 1), and the free-body diagram with balanced vertical arrows and an added applied force. All three credential-free scenarios passed in standalone Chrome, including follow-ups, resize, and end-lesson reset. Desktop captures were visually inspected.
- [x] Real Gemini Live passed the algebra and physics Chrome checks with typed input and streamed audio. Algebra preserved the axes while changing the slope. Physics kept the box and vertical forces while adding a rightward arrow.
- [x] Real Gemini Live passed the geometry regression in Chrome with two generated questions through a synthetic microphone. The same session relayed the theorem, a hypotenuse highlight, and streamed PCM to SoLoud.
- [x] All 47 backend tests and eight isolated Flutter board tests passed. Flutter analysis and the production web build passed. The native Windows test runner stopped at the missing Visual Studio C++ compiler for SoLoud.

## Limits

- Plots are affine functions on a fixed Cartesian viewport. Math labels use Unicode text.
- Gemini chooses its own diagram operations. Missing IDs or unsupported property combinations are rejected with feedback so it can retry. Board reveal order is deterministic, and the speech stream has independent timing.
- A human laptop microphone and audible speaker output were outside the automated Chrome checks. The manual steps remain in [README.md](../../../README.md).

# Sprint 04 · Adaptive teaching

## Verified

- [x] Beginner, Intermediate, and Advanced configure Gemini's initial teaching instructions. In-session simpler and deeper requests retain the selected preference.
- [x] The backend owns a bounded teaching record for each connection. Tests cover isolation, active-question eligibility, clarification, malformed updates, board references, and numeric assessment.
- [x] Chrome Demo passed the geometry ladder explanation, algebra rise-and-run correction and corrected answer, and physics static-friction comparison. The three teaching buttons sent requests through the same session.
- [x] Real Gemini Live received typed algebra prompts over one WebSocket. It explained slope, simplified while keeping the board, registered a check, marked “By one” incorrect, explained the two-unit rise on the graph, and then deepened the explanation with streamed audio.
- [x] Chrome with a synthetic microphone sent two spoken geometry turns to real Gemini Live. Gemini retained the triangle, changed its strategy to simplify, used a ladder in its answer, and streamed PCM into SoLoud.
- [x] All 54 backend tests and 10 isolated Flutter tests passed. Flutter analysis and the production web build passed. The full Windows Flutter test runner remains blocked by the Visual Studio C++ requirement for SoLoud.

## Remaining acceptance

- [ ] Test a human microphone, audible laptop playback, and echo cancellation in standalone Chrome. See the manual sequence in [README.md](../../../README.md).

Assessment guards require a recorded expected value and a parseable single-number response. Gemini evaluates open-ended answers in context. Reconnecting creates a fresh lesson, and teaching and board events follow their own timing alongside audio playback.
