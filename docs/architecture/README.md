# Architecture

The browser presents the lesson; the backend owns learning state and validates
provider output before it can change a whiteboard or contribute scored evidence.

```mermaid
flowchart TB
    UI[Flutter classroom] <-->|REST / WebSocket| Auth[Identity and ownership]
    Web[Next.js static website] --> Auth
    Auth --> Session[Lesson session and cancellation]
    Session --> Board[Validated board operations]
    Session --> Evidence[Assessment rubric and recommendations]
    Board --> DB[(Persisted board and learner records)]
    Evidence --> DB
    Session -. live adapter .-> Gemini[Gemini Live]
    Gemini -. speech .-> Avatar[Optional LiveAvatar renderer]
    Auth -. managed mode .-> Supabase[Supabase Auth]
```

| Layer | Source | Responsibility |
| --- | --- | --- |
| Public website | [web](../../web) | Product pages and silent preview; static export |
| Classroom | [Flutter](../../flutter_client/lib) | Whiteboard, keyboard input, captions, presentation and restoration |
| Lesson boundary | [main.py](../../backend/app/main.py) | WebSockets, provider output, interruption and validated events |
| Persistence | [workspace.py](../../backend/app/workspace.py) | Owned threads, transcripts, board revisions and read-only recaps |
| Learner model | [learner.py](../../backend/app/learner.py) | Deterministic scoring and next-step decisions |
| Identity | [identity.py](../../backend/app/identity.py) | Managed sessions and account lifecycle |

## Returning to a lesson

```mermaid
sequenceDiagram
    participant L as Learner
    participant C as Classroom
    participant A as FastAPI
    participant D as Persistence
    L->>C: Open saved lesson
    C->>A: Get owned thread
    A->>D: Read transcript, board, checks and recommendation
    D-->>A: Persisted evidence
    A-->>C: Board snapshot and bounded recap
    L->>C: Quick Recap / Practice / Continue
    C->>A: Connect when continuing
    A-->>C: Authoritative board revision
    Note over C,A: Recap creates no AI request or transcript message
```

## Boundaries

- **Local demo:** temporary SQLite, synthetic credentials, scripted teaching.
  Restarting the launcher creates a new fixture database.
- **Managed deployment:** Supabase Auth and a private PostgreSQL application schema.
  Setup does not automatically provision or migrate it.
- **Ownership:** identity determines access. A client-supplied resource ID is not authorization.
- **Board:** validated, versioned operations with revisions and stable item IDs.
  Reconnect restores committed state; interruption discards stale presentation.
- **Evidence:** scored bank answers and independently validated variants feed a
  heuristic model. Open-ended model feedback does not automatically prove mastery.
- **Providers:** live voice/video needs credentials and separate audience and runtime acceptance.

[Protocol](../reference/classroom-protocol.md) · [Learning model](../reference/learning-model.md) ·
[Identity](identity.md) · [Data isolation](data-isolation.md) · [Deployment](../operations/deployment.md)
