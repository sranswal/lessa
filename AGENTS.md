# Lessa coding agent instructions

- Keep development artifacts, test databases, browser profiles, caches and temporary files inside this project or the operating system temporary directory. Do not create sibling directories in the Lessa workspace.
- Use Git for source history. Do not create full project snapshots or duplicate source trees unless the user explicitly requests one. Preserve configured databases, secrets and user data.

- Product: Lessa, "where learning comes alive". An interactive voice-first AI teacher with deterministic, editable visual whiteboard.
- Selected stack: Flutter + FastAPI + Gemini Live. DO NOT replace with static content generation or image generation for diagrams.
- First acceptance demo: student asks about Pythagoras; Gemini speaks, tool-call draws right triangle and equations; student asks follow-up without resetting the session.
- Backend is the only place GEMINI_API_KEY may exist. Do not log raw audio or credentials.
- WebSocket public protocol: see README. Keep board messages versioned; untrusted LLM tool payloads pass Pydantic validation.
- Run backend tests with `cd backend && python -m pytest -q` (ensure PYTHONPATH or editable context).
- No paid persistence, auth, analytics, LMS, avatars, multi-agent framework or RAG in Sprint 01.
- Prioritize working vertical slice and low latency. Add tests and errors when modifying protocol.
- Demo mode is synthetic and intentionally has no voice; live mode requires a valid Gemini API key.
- Never claim a test was run unless executed; mark untested Flutter code where appropriate.
