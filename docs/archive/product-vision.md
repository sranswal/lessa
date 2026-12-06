# Lessa, where learning comes alive

Lessa is a voice-first, visually interactive teaching platform. A learner asks a question, sees the teacher explain and draw, tries a comprehension check, and returns later to the same learning context. The teacher should be interruptible and adapt explanations using evidence from the learner's work.

## Implemented in the existing product

- Flutter Web classroom with Gemini Live voice, Chat Mode, captions, microphone controls and tutor mute. FastAPI manages model sessions and validates board and teaching operations.
- A structured whiteboard for geometry, equations and diagrams. Versioned operations and stable element IDs support progressive rendering and saved board replay.
- Persistent subject, chapter, concept and open-topic classrooms with transcripts and lesson history. Class 10 Mathematics is the first curriculum. Physics and open-topic lessons already use the shared classroom.
- Mathematics diagnostics, authored assessment questions, evidence-based mastery estimates, misconception tracking, targeted practice, spaced reviews and teacher insights for the demo learner. Formative model feedback and independently scored attempts serve different roles.

## Current milestone

The classroom offers an opt-in human video surface powered by HeyGen
LiveAvatar Lite. It sends Gemini's existing speech to the renderer and
plays the paired audio and video over LiveKit. Voice-only and Chat Mode
remain available. The portrait prototype is retired from the lesson UI.

The presentation layer models speech, attention, teaching action and
expression independently. Validated board operations supply presentation
cues without changing the curriculum or the board protocol. The first
provider implements speaking, listening and interruption. Fine gaze,
expressions and precise tablet actions require a renderer with explicit
motion controls. See the [digital teacher guide](../guides/voice-and-video.md) for
setup, current verification and the asset acceptance gate.

## Previous prototype

The classroom adds an original provisional 2D teacher portrait. It maps lesson and playback events to idle, listening, thinking, speaking, interrupted and error poses. Validated lesson-check outcomes can change the expression. The desktop board and teacher panel use a 65/35 split and stack on narrower viewports.

Live animation samples an RMS envelope of 24 kHz mono PCM using the existing SoLoud voice cursor. It gates speaking on playback progress and pause state, and clears the envelope on interruption, mute and session teardown. This gives amplitude-driven mouth movement. The renderer can later take authored expression and viseme inputs. The interface also honors reduced motion.

The board stays authoritative for geometry. A live highlight or emphasis triggers gaze only after the renderer accepts the operation and finds its existing ID. The portrait looks toward the board on desktop and upward on the stacked layout. The renderer draws the exact highlight. The portrait currently uses panel-relative gaze rather than precise per-element pointing.

The scripted text-only demo walks through Pythagoras and a follow-up about the highlighted hypotenuse. It shows the teacher waiting for input, thinking and directing attention to the board, with actual captions and board operations from the existing Demo backend.

## Longer-term plans

1. **Embodied teacher.** Review character and voice identity, commission an authored rig if needed, improve expressive gestures and measure perceived timing with human listeners in Chrome.
2. **Visual classroom.** Coordinate narration with exact element-level attention cues across geometry, algebra, science and other subjects.
3. **Learner intelligence.** Keep observations, model inferences and verified assessment outcomes distinguishable. Validate any teaching strategy changes and mastery signals against learner work.
4. **Persistent learning spaces.** Extend curriculum metadata, history, and resumption to more subjects while keeping Class 10 Mathematics available.
5. **Personalized journeys.** Use diagnostics, formative checks, targeted practice, and spaced revision to choose a learner's next step. Evaluate outcomes across repeated learning sessions.
6. **Polished educational product.** Improve onboarding, device settings and responsive accessibility. Design production identity, privacy, institution-facing insights, and scalable deployment as separate product work.

## Previous avatar rendering decision

Flutter CustomPainter ships the first avatar without another runtime, artwork download, or editor export. The existing brand assets contain a logo and fonts, so the portrait is original code-drawn artwork. A repaint listener and boundary isolate the portrait's frame updates from board layout. Chrome smoke testing can establish rendering compatibility. Frame-time and audio-output latency measurements remain separate checks.

Rive Flutter 0.14.11 documents support for Flutter Web with both renderers. It depends on rive_native and requires an authored .riv file. Rive's runtime is MIT-licensed. Editor/export terms and rights to the specific artwork are separate considerations. A future Rive integration should verify dependency resolution, renderer and Wasm behavior, offline loading, licensing and frame time in this project before adoption.

- [Flutter CustomPainter API](https://api.flutter.dev/flutter/rendering/CustomPainter-class.html)
- [Rive Flutter package](https://pub.dev/documentation/rive/latest/)
- [Rive runtime licensing](https://rive.app/use-cases)
- [Rive editor and export pricing](https://www.rive.app/pricing)

## Subject classrooms

Students choose a subject, meet its teacher, and start an open conversation. They can resume a saved conversation with its whiteboard or start a separate one. A subject provides teaching context and allows questions outside the Class 10 syllabus. Class 10 Mathematics chapters, concepts, quizzes, practice and progress are accessible through the Mathematics workspace.

The backend defines stable teacher identities for Mathematics, Physics, Chemistry and Programming in `backend/app/subject_teachers.py`. Voice and personality are selected by subject. Existing SQLite and PostgreSQL records retain their IDs. Initialization adds fixed subject records and storage anchors idempotently. New open conversations expose a null `topic_id` and the learner's questions do not create curriculum nodes. A resumed conversation uses its saved messages, board and teaching context. A fresh conversation starts with a clean board and may use recent summaries and check observations from the same learner and subject.

The charcoal whiteboard keeps existing validated operations, revisions and presentation timing. Production video requires an independently approved face and voice pairing. See `docs/guides/voice-and-video.md` for the availability rules and quality checks. Demo mode uses scripted local examples and Chat Mode.

