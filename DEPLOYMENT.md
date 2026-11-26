
# Lessa hosting assessment

## No-Git release with Vercel and Render

Publish the Flutter frontend to Vercel from a local prebuilt bundle. Run FastAPI as one Render Web Service using an uploaded container image and Neon. Vercel supports Python WebSockets, but sockets are pinned to a function instance and close at its duration limit. Lessa currently coordinates running lessons inside one API process. The split keeps its current behavior for the demo. [Vercel Python WebSockets](https://vercel.com/i/wsgi-vs-asgi) · [Render WebSockets](https://render.com/docs/websocket)

From the repository root, build and push the API image to your registry, then select **Existing Image** when creating a Render Web Service. Use the image digest for the release:

```powershell
$image = 'docker.io/YOUR_ACCOUNT/lessa-api:sprint10'
docker buildx build --platform linux/amd64 --tag $image --push ./backend
```

Set the health check to `/health` and configure the backend variables below. The image already starts Uvicorn on the Render-provided port. [Render image-backed services](https://render.com/docs/deploying-an-image)

Once the Render API hostname is known, run these commands from `flutter_client`. Sign into Vercel when prompted. Use the final Vercel frontend origin in `LESSA_ALLOWED_ORIGINS` before verifying login and voice:

```powershell
./prepare-vercel.ps1 -WebSocketUrl 'wss://YOUR-API-HOST/ws/lesson'
npx vercel link --cwd ./build/vercel
npx vercel deploy --prebuilt --prod --cwd ./build/vercel
```

The staged bundle contains only the web build and Vercel output configuration. The WebSocket URL is public, and the client derives its HTTPS API origin from it. [Vercel prebuilt deploys](https://vercel.com/docs/cli/deploy#prebuilt)

### Vercel-only preview

To evaluate an all-Vercel setup, create a separate FastAPI project from `backend` using `npx vercel link --cwd ./backend`. Set the backend variables below for that project, enable Fluid compute, then use `npx vercel deploy --cwd ./backend` for a preview. Build the Flutter frontend with the preview's `wss://` endpoint and allow the resulting frontend origin on the backend. The backend upload context excludes local secrets, SQLite files, tests, and the virtual environment. [FastAPI on Vercel](https://vercel.com/docs/frameworks/backend/fastapi)

Before promoting an all-Vercel preview, verify that Chrome negotiates the authenticated lesson WebSocket, a full voice session stays connected, and a dropped connection can be resumed. Lessa's one-active-run check is process-local, so concurrent access to the same lesson across function instances needs shared coordination before general release.

Set these backend variables:

| Setting | Value |
| --- | --- |
| `NEON_CONNECTION_STRING` | Neon PostgreSQL connection string. Keep it in the backend secret store. |
| `LESSA_POSTGRES_SCHEMA` | Use `lessa_hackathon` to isolate hosted data from the default local QA schema. |
| `LESSA_DB_PATH` | Leave unset for Neon. For SQLite fallback, point this to the mounted disk. |
| `LESSA_ALLOWED_ORIGINS` | Exact HTTPS frontend origin, without a trailing slash. Separate additional approved origins with commas. |
| `LESSA_ALLOW_LEGACY_WS` | `false` |
| `LESSA_DEMO_PASSWORD` | Strong randomly generated backend secret to provision `ananya.sharma@lessa.demo` in a fresh hosted database. Neon startup preserves the existing password. |
| `LESSA_TEACHER_PASSWORD` | Separate strong secret to provision `teacher@lessa.demo` on a new database. Startup preserves an existing teacher's password. |
| `GEMINI_TEXT_MODEL` | Server-side text model override for Chat Mode. The default is `gemini-3.5-flash-lite`. |
| `DEMO_MODE` | `false` for student voice lessons. |
| `GEMINI_API_KEY` | Required for student voice lessons. Configure it as a backend secret only. |
| `GEMINI_MODEL` | Verify the Live model against the rehearsal project's supported models before enabling Live. |

The configured origin list gates REST CORS and WebSocket handshakes. An authorized lesson still requires a valid session token and ownership of the requested thread. The app sends the token in an offered WebSocket subprotocol and the API negotiates only `lessa.v1`. Exclude `Authorization` and `Sec-WebSocket-Protocol` from request, tracing, and proxy logs. Tokens are stored as hashes server-side and remain in browser local storage across refresh. Serve first-party scripts and test a content security policy against the production Flutter renderer. Use a top-level HTTPS page and allow microphone access for the site's own origin, then test browser permission, device selection and playback before a Live recording. [MDN microphone security requirements](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)

## Persistence and cost

### Neon PostgreSQL

Set `NEON_CONNECTION_STRING` as a backend secret and leave `LESSA_DB_PATH` unset to use Neon. Lessa uses the `lessa` schema and requires permission to create it. Install the backend requirements before starting the API. Check that `/health` reports `storage: postgresql`. A persistent service disk is unnecessary when all workspace data is in Neon.

To move an existing SQLite workspace, stop the SQLite API so writes are frozen. Run the one-time import from `backend`, using the existing SQLite file and a new local backup path:

```powershell
python -m app.migrate_sqlite PATH_TO_EXISTING_SQLITE --backup PATH_TO_NEW_BACKUP
```

The import copies and verifies the application rows in one PostgreSQL transaction, including accounts and session hashes, learner activity and evidence, lesson transcripts and board revisions. It requires an empty destination workspace. Keep the SQLite backup outside the public web directory. For rollback, stop the API and set `LESSA_DB_PATH` to the recovery file. Any writes after the Neon cutover stay in Neon.

### SQLite fallback

SQLite WAL mode fits the invited demo and a single API instance. Keep the database and its WAL/SHM files under the disk mount. Use SQLite's online backup mechanism and test a restore. Render disks attach to one instance and deployments may interrupt active sockets. FastAPI's active-run ownership is also process-local, so keep one worker. Free web services spin down and have ephemeral storage. [Render pricing](https://render.com/pricing) · [Render disks](https://render.com/docs/disks) · [Render free services](https://render.com/docs/free)

Consider PostgreSQL when concurrent users, managed backups, or multiple backend instances warrant it. Render lists databases from $6/month before storage. This codebase uses SQLite-specific schema, queries and WAL behavior. A PostgreSQL migration needs a data and query migration plus shared coordination for active lesson runs. [Render Postgres](https://render.com/docs/postgresql)

## Public access and Gemini usage

Everyone using the student demo login sees the same workspace. The separate teacher login can see Ananya's progress alongside six labeled sample students. Keep access invited, use fresh deployment credentials and provision a separate demo database. Put login throttling at the ingress before scrypt, keyed by IP and account. Enforce WebSocket open-rate and concurrent-connection limits. Origin enforcement helps browsers, while server-side token checks and limits still apply to direct clients.

Keep Live access invited while evaluating costs. Before enabling Live on a public endpoint, cap concurrent provider sessions, session duration, audio volume and request rates per account. Provide an operator shutoff, monitor failures and usage, and configure Gemini project quotas and billing alerts. Pricing and limits vary by model and usage. [Gemini API rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) · [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing)
