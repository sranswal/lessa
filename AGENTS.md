# Lessa coding agent instructions

- Keep development artifacts, test databases, browser profiles, caches and temporary files inside this project or the operating system temporary directory. Do not create sibling directories in the Lessa workspace.
- Use Git for source history. Do not create full project snapshots or duplicate source trees unless the user explicitly requests one. Preserve configured databases, secrets and user data.
- Work on `main` only. Do not create additional branches unless the owner explicitly changes this preference.

- Product: Lessa, "where learning comes alive". An interactive voice-first AI teacher with deterministic, editable visual whiteboard.
- Selected stack: Flutter + FastAPI + Gemini Live. DO NOT replace with static content generation or image generation for diagrams.
- First acceptance demo: student asks about Pythagoras; Gemini speaks, tool-call draws right triangle and equations; student asks follow-up without resetting the session.
- Backend is the only place GEMINI_API_KEY may exist. Do not log raw audio or credentials.
- WebSocket public protocol: see `docs/reference/classroom-protocol.md`. Keep board messages versioned; untrusted LLM tool payloads pass Pydantic validation.
- Run backend tests with `cd backend && python -m pytest -q` (ensure PYTHONPATH or editable context).
- The original Sprint 01 restriction on persistence/auth/avatars is historical. Preserve the existing Supabase identity/PostgreSQL boundary, local SQLite fixtures, and optional teacher adapters; do not introduce new services or paid usage without authorization.
- Prioritize working vertical slice and low latency. Add tests and errors when modifying protocol.
- Demo mode is synthetic and intentionally has no voice; live mode requires a valid Gemini API key.
- Never claim a test was run unless executed; mark untested Flutter code where appropriate.
- Public-readiness work must preserve history and untracked work. Use Conventional Commits and explicit file lists when staging; never add local data, credentials, chat exports or unreviewed submission assets.
- The provider-free clean-clone and judge path is `docs/getting-started.md` and `docs/guides/demo.md`. Publication status and prior-work disclosure are in `docs/submission/readiness.md`; lifecycle evidence is indexed in `docs/codex/README.md`.
- Run targeted checks first, then one final backend/browser regression for runtime changes. Documentation-only changes need `python scripts/check_docs.py`, relevant packaging tests and presentation review. Use `python scripts/test_flutter_components.py` for pure Flutter tests when native audio tooling is unavailable; this does not test hardware audio. CI also exercises the compiled Web classroom.
- Create source releases from a clean committed tree with `python scripts/package_pilot.py --source-only <output.zip>`. Do not push, publish, create a remote repository/release, deploy, or rewrite history without explicit approval.
