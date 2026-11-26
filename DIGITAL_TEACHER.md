# Real-time digital teacher

## Integration

Gemini Live remains responsible for voice, conversation, tool calls and teaching decisions. FastAPI validates and persists board and learner activity independently of video. In a Live class, select **Start with teacher video**, **Start voice lesson**, or **Start Chat Mode**. Video starts only when explicitly selected. The scripted Demo stays text-only.

**HeyGen LiveAvatar Lite** is the first renderer. Its media WebSocket accepts the existing 24 kHz mono PCM16 without resampling. Its documented listening commands and utterance IDs make it possible to control interruptions and discard stale responses. The viewer receives synchronized remote audio and video from LiveKit. Flutter displays one HTML video element, so the paired tracks share a playback surface and SoLoud receives no tutor PCM while video owns output. The only user microphone connection remains Lessa's Gemini lesson WebSocket.

FastAPI checks lesson ownership before opening a provider session. The browser receives short-lived, scoped room and media connection data. The API key and management token stay server-side. The service limits each learner to one live lease in the current single-worker architecture, stops it on client teardown when reachable and bounds provider duration to limit orphaned sessions. Video is disabled in Demo mode. Production rollout requires distributed lease coordination and approval for sending tutor audio to the rendering vendor.

The Web gateway sends an approximately 600 ms first chunk, batches subsequent speech at about one second, and flushes short replies at turn completion. It waits for a decoded frame, both media tracks and a connected command socket before starting the Gemini lesson. During interruption it immediately locally mutes, clears pending PCM and sends `agent.interrupt`. New audio waits for the matching clear acknowledgment. Only the correlated next utterance can reopen playback. If the provider fails mid-turn, the media surface is disconnected and the interrupted reply remains silent. A subsequent reply uses Lessa's audio-only path. Re-enter video by ending the voice session and starting with video again.

The desktop classroom keeps the whiteboard dominant. The video surface scales with the teacher panel. The teacher state has independent speech, attention, teaching action and expression fields. Captions, learner feedback and validated board updates keep their existing data path. A queued board update from an interrupted turn can still render its committed content, while the obsolete presentation cue is suppressed. Lite consumes only supported idle/listen and speech behavior. Board focus, writing, gaze targets and expressions remain renderer-independent presentation data.

### Local setup

Set `DEMO_MODE=false`, `GEMINI_API_KEY` and an authorized `LIVEAVATAR_API_KEY` in the backend environment. Sandbox mode is an opt-in 60-second technical preview with the provider's designated face. For production, set `LIVEAVATAR_SANDBOX=false` and configure one reviewed pairing per subject, such as `LESSA_AVATAR_PAIR_MATH=<approved-uuid>:Kore`. Audition the exact Gemini model and voice with the authorized avatar before recording a pairing. The server verifies the configured voice against the subject teacher and rejects the sandbox face in production. Missing pairings leave the classroom in Voice Mode. Production video starts only from the explicit video control and can incur charges. The adapter loads LiveKit only after that action. [LiveAvatar sandbox integration guide](https://github.com/heygen-com/liveavatar-agent-skills/blob/master/skills/liveavatar-integrate/SKILL.md)

The Web client reports the configured time limit separately from early disconnects and continues the same Gemini lesson in Voice Mode. The current clock is an estimate based on the request start and the provider session limit. An early disconnect still requires provider evidence to determine its cause.

Use standalone Chrome on localhost or HTTPS. If Chrome blocks remote audio, use **Enable teacher sound**. Ask for a visual Pythagoras explanation, interrupt during the reply, ask for a simpler example, mute and unmute during separate turns, switch to Chat Mode, and end and reopen the lesson. Confirm one audible voice, a continuous board, no stale output, and persisted transcript and board. Repeat in a fresh video session and check the network, browser task manager and WebRTC stats for connection stability, CPU, bitrate and dropped frames. Measure first media frame, first PCM arrival, first send, provider acceptance and provider speaking events with debug timing. Use an external capture for actual speaker output and lip-to-audio alignment. Frame and service event timestamps cannot establish device latency by themselves.

### Capture one sandbox session

Open the preview with `?teacherDiagnostics=1`. Capture a Chrome Performance trace, or run the following in DevTools after ending the session. Marks use the browser clock and contain no speech, transcripts or credentials.

```javascript
console.table(performance.getEntriesByType('mark')
  .filter(entry => entry.name.startsWith('lessa:teacher:'))
  .map(({name, startTime, detail}) => ({name, ms: startTime, detail})));
```

Compare **requested → first_frame**, **pcm_received → audio_sent → audio_accepted**, **speaking → frame_during_speech**, and **locally_muted_on_interrupt → interrupt_acknowledged**. Use **first_caption** and **board_presented** to compare visual events with the same browser timeline. The **stop** mark includes total and dropped video frames when Chrome exposes them. Use Chrome Task Manager and `chrome://webrtc-internals` for CPU and transport metrics. For actual A/V offset and response to human interruption, use a capture with speaker audio and frame-by-frame review. The first decoded frame after a speaking signal is an approximation and can include preceding media.

### Educator identity and compositing

The public studio catalog suggests auditioning **Alessandra in Grey Sweater**, **Amina in Blue Suit**, and **Rika in Blue Suit** in landscape framing. Those are candidates from the published catalog. Account availability, eye contact, listening motion, visual quality, and suitability across learners still require an authorized live audition. Keep the sandbox identity for transport verification and use the same Gemini passage and interruption sequence for each audition. [LiveAvatar stock and custom avatars](https://docs.liveavatar.com/docs/core-concepts/avatars)

LiveAvatar documents stock studio avatars with green backgrounds and client-side chroma key. A landscape studio stream could be composited over a classroom backdrop while the original remote media element remains the audio source. Compare hair and hand edges, green spill, body framing, GPU load and A/V offset against the plain video view before shipping. [LiveAvatar background replacement guide](https://docs.liveavatar.com/docs/guides/change-background)

## Provider evaluation

| Provider | Fit for Lessa | Motion, cost and identity tradeoffs |
| --- | --- | --- |
| HeyGen LiveAvatar Lite | Direct 24 kHz PCM, tagged speech events, explicit start/stop listening, interrupt and LiveKit WebRTC. Native Flutter Web bindings are unnecessary with JS and an HTML video. | Stock or authorized custom live assets. Sandbox for a short proof and paid credits/quota for deployment. The documented Lite commands expose no exact gaze, pose, expression, hand or prop trajectory API. Test the approved asset's framing and idle quality. |
| Simli | The published browser client streams 16 kHz mono PCM16 and clears its speech buffer on interruption. Lessa would add a 24-to-16 kHz resampler. The client offers WebRTC transport and a first-frame readiness signal. | Vendor publishes usage-based rates and custom faces. Image-to-face and published latency claims provide limited evidence for upper-body motion or a controllable tablet. |
| Anam | First-party Python audio passthrough demo accepts 24 kHz PCM16 and documents interruptible synchronized A/V. JS video SDK and server token flow are available. | Promising alternate for facial quality. Director Notes are documented for supported delivery flows. Their effect with raw Gemini audio requires a vendor proof. Commercial use and custom identity slots are plan-specific. |
| Tavus CVI | Base64 Audio Echo bypasses the core pipeline and streams audio using Daily app messages with sample rate, inference ID and completion fields. It is a viable Gemini renderer. The microphone echo variant leaves interruption handling to the stream owner. | Custom replicas and video-based training are available under selected plans. Compare Daily Echo cancellation, idle behavior and approved upper-body framing in a separate trial. |

All four require an approved licensed stock asset or documented consent and usage rights for a real likeness. Browser startup, latency, resource use, framing, idle motion, and lip-sync quality depend on the asset, network and selected plan. Vendor documentation establishes interfaces. An actual desktop session is the acceptance gate for appearance and timing.

## Tablet and stylus

LiveAvatar supports custom half-body framing. Its video workflow requires source footage and a consent recording and advises stable posture with minimal gestures. Its image workflow permits objects below the face. An approved half-body image or stable capture could show a tablet and stylus. Prop persistence during listening and speech needs an actual trial. Natural facial and body movement learned from capture is a separate quality check.

Precise drawing requires controllable upper-body and wrist/hand pose, stylus orientation and contact, tablet and camera calibration, gaze targets, and time-coded board strokes. The Lite event interface exposes no arbitrary stylus trajectory control. A hybrid classroom can keep the live face and animate a separate tablet or pen layer from the same validated whiteboard paths. The current coordinator already identifies demonstrations, writing and highlights. [LiveAvatar avatar requirements](https://docs.liveavatar.com/docs/core-concepts/avatars) · [Lite event interface](https://docs.liveavatar.com/docs/lite-mode/events)

### Studio presentation timeline

Flutter's `PresentationTimeline` applies validated whiteboard events in revision order. A visible edit can emit a motion with a qualified operation ID, a board element ID, ordered normalized strokes, a start time, a duration, and time-based progress or cancellation. The board traces geometry and reveals text from this timeline while captions and playback run independently. A highlight on the same element can run alongside its stroke reveal.

Interruption advances the epoch and cancels active motion immediately. Older queued operations still update the board because FastAPI already validated and persisted them. They emit no obsolete attention or writing cue. Ending, switching, or disconnecting clears any remaining local work, and the next session initializes from the saved board snapshot with the ink already visible.

For a studio trial, use a vendor-approved landscape upper-body stream in the same visual plane as the board. Key the studio background in a video-only compositing layer and keep the source media element as the single audio output. A future calibrated hand and prop rig can consume the normalized strokes. Physical tablet contact and frame-exact stylus synchronization require that renderer.

The video adapter reports startup timeout, provider disconnect, LiveKit media loss and bridge failure separately. The classroom clock detects the configured lease limit, and a provider disconnect close to that limit is classified as expected expiry. Local surface closure has its own timing mark. Voice resumes with the next reply on the same Gemini connection and preserves the current board. These categories help investigate a recurrence. The earlier disconnect remains unclassified without a trace from that session.

During a live rehearsal, compare the new `presentation_interrupted` and `presentation_speech_started` marks with the existing local mute, provider acknowledgment, frame, caption, and board marks. Check the recording for the actual end of audible speech and for whether the next response starts cleanly. Browser marks alone do not measure either listener perception or mouth-to-audio offset.

## Verification

### Teacher Studio

Enable `LESSA_TEACHER_STUDIO=true` on the development backend and sign in with the provisioned teacher account. Open **Teacher Studio**, select a subject, and save the profile. The Studio writes versioned overrides to the existing workspace database. The classroom resolves those overrides through the same subject registry, and a live connection pins the identity it opened with.

The Studio reads the account’s LiveAvatar catalog. Select a candidate to save a pending pairing. Compare the same short Gemini Live sample in English, Hindi, and Hinglish, then play it through the avatar to assess how the face and voice work together. Gemini generation and non-sandbox video each have separate consent dialogs. The sandbox identity is available for a 60-second technical rehearsal and cannot be assigned to a subject. Changing an approved face or voice returns the pairing to pending.

For a physical writing trial, custom half-body capture with a visible tablet can establish how an asset frames the prop. Lite exposes listening, speech, and interruption, with no writing or gaze target controls. A separate tracked hand layer would require camera and tablet calibration and stable body anchors. A hybrid face-video and upper-body setup must additionally preserve identity at the camera seam, sync contact to the existing stroke timeline, and stop contact on interruption. Stock green-screen footage is suitable for testing background composition after the account and candidate are verified. It provides no pen-contact signal.

### Earlier classroom milestone

The backend suite passed 94 tests, including mocked sandbox and production requests, invalid configuration rejection, and lease teardown. Four Node bridge tests covered speech routing, interruption, readiness, teardown and diagnostic metadata. Eighteen Flutter tests passed in the isolated widget harness, including presentation ordering, stale cue suppression and reset. Flutter analysis and the production Web build passed.

The scripted Pythagorean lesson ran in the in-app Chromium browser. The board displayed the triangle and its hypotenuse highlight, the follow-up used the same diagram, and reopening the class restored the board and transcript. The scripted session carried no provider video or spoken audio.

An authorized `LIVEAVATAR_API_KEY` was unavailable to the backend at the most recent preflight. Sandbox specifies its avatar automatically. Provider-rendered video, audibility, human barge-in, lip sync, rendering performance and a live recording remain pending standalone Chrome acceptance.

## References

- [LiveAvatar Lite events](https://docs.liveavatar.com/docs/lite-mode/events) and [official server/LiveKit integration architecture](https://github.com/heygen-com/liveavatar-gpt-live-demos/blob/master/docs/ARCHITECTURE.md)
- [LiveAvatar session token](https://liveavatar.readme.io/reference/create_session_token_v1_sessions_token_post), [session start](https://liveavatar.readme.io/reference/start_session_v1_sessions_start_post), and [stop](https://liveavatar.readme.io/reference/stop_session_v1_sessions_stop_post)
- [Simli product and pricing](https://www.simli.com/) and [browser client](https://github.com/simliai/simli-client)
- [Anam audio passthrough](https://github.com/anam-org/python-sdk/blob/main/examples/avatar_audio_passthrough.py), [expression capabilities](https://anam.ai/interactive-avatars/photorealistic), and [plans](https://anam.ai/pricing)
- [Tavus Echo Mode](https://docs.tavus.io/sections/conversational-video-interface/echo-mode) and [plans](https://www.tavus.io/pricing)
