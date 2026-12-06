# Lessa 2.0 architecture decisions

Sprint 02.1 selected Supabase for both Auth and PostgreSQL. This file retains the earlier discovery alternatives. The [current deployment guide](../../operations/deployment.md) describes the consolidated design.

Proposed · 28 November 2026 · inspected at `62f92ee`. A proposal becomes accepted when an owner records the decision, alternatives, approved scope and evidence from the relevant spike.

## ADR 01 · Public HTML with an independent Flutter application

| Option | Benefits | Costs and decision |
| --- | --- | --- |
| Static Next.js, TypeScript and Tailwind plus Flutter | Pre-rendered metadata, indexable content, familiar typed React interaction, independent and cacheable public build. | Two UI stacks and deployment artifacts. Approve a small spike. Static export means auth, rewrites and cookies belong to ingress/backend, and the brochure build needs no Node server. Tailwind is a build-time preference subject to approval. |
| Flutter only | One build system, strongest reuse of actual classroom renderer. | Larger public bootstrap and weaker document semantics and search fit. Retain Flutter for the interactive authenticated product. |
| Astro plus a TypeScript preview island | Static-first with selective hydration, good fit for a mostly editorial site. | One more framework choice if React is already the team's standard. Prefer Astro if the Next prototype misses its JavaScript/accessibility budget or upcoming pages are almost entirely editorial. |
| Plain HTML/CSS/TypeScript | Smallest runtime and deployment footprint. | Manual routing, templating and content maintenance. Suitable fallback for a very small brochure. |

Render the preview as DOM plus accessible SVG/canvas rendering with a text equivalent. Drive it from reviewed fixture events inspired by the versioned classroom protocol. Keep a contract check between fixture and protocol. This avoids starting Flutter, opening a socket or booting a provider on the public page. Build on supported, pinned framework versions after review. [Next static exports](https://nextjs.org/docs/app/guides/static-exports) · [Next support policy](https://nextjs.org/support-policy) · [Flutter Web FAQ](https://docs.flutter.dev/platform-integration/web/faq) · [Astro islands](https://docs.astro.build/en/concepts/islands/)

## ADR 02 · Deployment and routing boundary

Recommended one canonical browser origin with public static routes at root, Flutter at `/app/`, authenticated FastAPI routes at `/api/`, and a long-lived WebSocket route at `/ws/lesson`. The ingress serves static assets or routes to FastAPI. Flutter base path, SPA reloads, OAuth callbacks, cookie scope, service-worker scope if used, and forwarded origin handling are first-sprint checks. Avoid a blanket SPA fallback that swallows API, auth callback, socket or static errors. Cache hashed assets, and use private/no-store responses for account routes. Preview assets are first-party and separately cacheable. A separate app origin can provide stronger isolation if ingress or script trust warrants it. Evaluate auth cookie locality and avoid domain-wide cookies in that variant.

FastAPI acts as the browser backend for frontend. A managed identity service handles account proof, while FastAPI owns local sessions, roles, eligibility and lesson entitlement. Prefer Supabase Auth pending a disposable spike. Keep app data in Lessa-managed PostgreSQL. Production PostgreSQL is authoritative. SQLite stays useful for local, isolated regression tests and replay, with PostgreSQL coverage for deployment-relevant paths. Mobile may later use native OAuth PKCE and a bearer exchange with the same internal principal. See [identity and data migration](auth-and-data-migration-plan.md).

Start with one ASGI worker on a WebSocket-capable service, separate staging and production databases, managed backups, secrets, and a health/readiness distinction. WebSocket upgrades, idle policies, draining, deployment reconnect, and writable container paths need an actual release test. Scale horizontally only after active-run ownership and provider leases use shared, expiring reservations with fencing or another durable coordination mechanism. [Render WebSockets](https://render.com/docs/websocket)

## ADR 03 · Preserve the classroom contract

Keep the validated tool schemas, atomic board operations, revisioned events, curriculum, deterministic rubrics, and learner heuristics. Pull only the provider-specific logic out of `main.py` behind narrow audio/text, event and teardown boundaries. Start with Gemini and existing deterministic fixtures, and keep the avatar renderer as a separate optional interface. The canonical app events remain model-independent. Provider audio and control events stay bounded and cancellable. Persist transcripts and board/check events through the existing domain, with idempotent writes and server ownership. Reopen from the last authoritative board and bounded context. Use a fresh provider connection unless a later tested provider-neutral resumption path is justified.

Every paid session requires a server-checked entitlement and reservation before provider startup. Account and IP rate limits, concurrency, audio bytes, wall time, and daily project budgets apply to voice, text, question generation and avatar auditions as appropriate. Close on disconnect, timeout or revoked account. Measure first text/audio response and error rates from redacted timings. Keep raw media out of telemetry.

Provider eligibility is part of that entitlement. The current Gemini API terms restrict API clients directed to or likely to be accessed by under-18s. Use the existing Gemini integration only in an approved environment. Evaluate a separately contracted provider for student-facing Live use if the target audience includes minors. Require a real compatibility and terms review before selecting a replacement. [Gemini API age requirements](https://aistudio.google.com/docs/terms#age-requirements)

## ADR 04 · Authorization and isolation

Use internal immutable principal IDs, explicit role assignments, and scope queries by owner and environment. Authorize every object in REST and WebSocket paths, including thread updates, board replay, assessment results, recommendations and future support actions. Bind a short-lived single-use socket ticket to the authorized thread and session and check the exact browser Origin. Use replay-safe consumption and explicit close on revocation. Keep legacy anonymous sockets off for real accounts. Consider PostgreSQL RLS only as tested defense in depth against the connection-pooling model. Future institutional access needs membership and explicit scoped grants, with no implicit teacher visibility from a client flag.

## Proposed repository layout

| Location | Responsibility |
| --- | --- |
| `web/` | Static public site, content, preview fixtures/renderer and browser tests for this surface. |
| `flutter_client/` | Existing authenticated UI, classroom and audio/board presentation. Preserve the directory. |
| `backend/app/` | Existing FastAPI app and domain code. Introduce identities/sessions, provider adapters and cost controls in small reviewed slices. |
| `backend/migrations/` | Ordered application schema revisions, fixtures and migration/rollback rehearsal instructions. Tool choice pending. |
| `tests/e2e/` | Cross-surface browser tests using isolated accounts and deterministic providers. |
| `.github/workflows/` | CI and gated release packaging. |
| `docs/product-2.0/`, future `docs/evidence/` | Discovery decisions and verified engineering evidence. |

Open approval decisions are sequenced in the [roadmap](product-roadmap.md). Operational and minor-access boundaries are in the [security and privacy plan](security-and-privacy-plan.md).
