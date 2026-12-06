# Classroom protocol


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
