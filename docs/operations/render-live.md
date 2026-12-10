# Live teaching on Render

Use `live:application` for Gemini and LiveAvatar with managed accounts. The
existing `pilot:application` remains scripted and rejects provider keys. Both
launchers retain HTTPS origin checks, Supabase sessions, the restricted PostgreSQL
runtime role, verified TLS, and the same Next.js/Flutter front door.

## Service settings

After these changes are committed and pushed by the owner, deploy that commit.
Leave Root Directory empty. Keep Build Command `bash scripts/render-build.sh`,
Health Check Path `/health`, and **one instance**. Start Command:

```sh
python -m uvicorn --app-dir backend live:application --factory --host 0.0.0.0 --port "$PORT" --workers 1 --no-access-log --ws-max-size 1048576 --ws-max-queue 16 --timeout-keep-alive 5 --timeout-graceful-shutdown 15
```

One worker and one instance are required by the current in-memory lesson/avatar
leases. Deployments interrupt active lessons; end them before deploying.

Keep these existing environment settings (do not rotate the session key):

| Variable | Value |
| --- | --- |
| `LESSA_AUTH_ORIGIN` | `https://try-lessa.onrender.com` (no trailing slash) |
| `DATABASE_URL` | Existing `lessa_runtime` connection, `sslmode=verify-full`, absolute `sslrootcert` path |
| `SUPABASE_URL` | Existing project URL |
| `SUPABASE_PUBLISHABLE_KEY` | Existing publishable key |
| `SUPABASE_SECRET_KEY` | Existing server secret |
| `LESSA_SESSION_ENCRYPTION_KEY` | Existing persistent Fernet key |
| `LESSA_POSTGRES_MIGRATE` | `false` |
| `PYTHON_VERSION` | `3.12.16` |
| `NODE_VERSION` | `24.21.0` |

Add provider settings in Render's environment editor, never frontend build defines:

```dotenv
GEMINI_API_KEY=<your Gemini API key>
GEMINI_MODEL=gemini-3.8-live
LIVEAVATAR_API_KEY=<your LiveAvatar API key>
LIVEAVATAR_SANDBOX=true
```

`GEMINI_MODEL` is optional and shown at the application's current default; the
key's project must have access to that Live API model. The launcher sets
`DEMO_MODE=false` and `LESSA_MANAGED_LIVE=true` itself, as well as the existing
managed authentication and TLS controls. Do not set `LESSA_DB_PATH`. Keep the
existing Supabase redirect allowlist pointed at this origin. No database migration
is introduced. Managed practice generation retains its existing deterministic path.
Live Chat Mode uses the separate optional `GEMINI_TEXT_MODEL` setting (default
`gemini-3.5-flash-lite`); do not put an audio-only Live model in that setting.

## Avatar preview versus full video

`LIVEAVATAR_SANDBOX=true` enables the existing **60-second technical preview**
using the designated sandbox avatar. This tests the connection; it is not the
approved subject teacher video experience.

For full video, set `LIVEAVATAR_SANDBOX=false` and supply approved avatar/voice
pairs for the subjects you want to enable:

```dotenv
LESSA_AVATAR_PAIR_MATH=<approved-avatar-uuid>:Kore
LESSA_AVATAR_PAIR_PHYSICS=<approved-avatar-uuid>:Charon
LESSA_AVATAR_PAIR_CHEMISTRY=<approved-avatar-uuid>:Aoede
LESSA_AVATAR_PAIR_PROGRAMMING=<approved-avatar-uuid>:Puck
```

Use your real approved avatar IDs, not the sandbox avatar ID. Subjects without a
valid pairing remain voice-only. If a teacher revision exists in the database,
its approved pairing takes precedence over these environment defaults. The live
launcher does not enable Teacher Studio. Full sessions retain the 600-second cap.

## Manual verification after deployment

1. Check `/health` returns `demo_mode: false`. This confirms runtime mode, not
   provider credentials, quota, or media connectivity.
2. Sign in and open a saved/new Mathematics class. Choose voice mode, allow the
   microphone in Chrome, and ask “Explain Pythagoras and draw a right triangle.”
   Confirm spoken output and board updates, then interrupt with a follow-up.
3. Open the 60-second technical preview, or **Start Learning with Video** after
   configuring an approved pair. Confirm moving video and synchronized speech.
   Use **Enable teacher sound** if the browser blocks autoplay.
4. End the lesson. Confirm video stops, reopen the saved class, and check its
   messages/board/recap. Check another account cannot access that lesson.

Live provider acceptance requires valid credentials, quota and a real microphone/
browser. Automated tests use synthetic provider responses and incur no provider usage.

To return to scripted teaching, switch back to `pilot:application`, remove both
provider API keys from the service (including inherited environment groups), and
redeploy. The pilot forces demo mode and disables managed live access.

See [Render deployment](https://render.com/docs/deploys) and
[health checks](https://render.com/docs/health-checks), plus the existing
[voice/video guide](../guides/voice-and-video.md).
