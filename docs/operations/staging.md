# Sprint 06 staging rehearsal

## Infrastructure and startup

Use an approved Linux host with nginx, an operator-managed DNS name and HTTPS
certificate, Python 3.12, outbound HTTPS to Supabase Auth, and TCP 5432 to the
dedicated synthetic-data project. Prefer the direct database endpoint where IPv6
works. Verify the IPv4 session endpoint separately before selecting it. Expose
only HTTPS at ingress and keep port 18765 on loopback.

1. Follow [the deployment build](deployment.md). Record the archive digest,
   exact Git SHA and tool versions. Verify the companion SHA-256, then check
   that the archive names match the manifest plus release.json and verify every
   manifest digest. Extract into an empty release directory. Create a venv and
   install backend/requirements.txt using the deployment Python.
2. Complete the [database preflight and approval](database-runtime.md). Inject
   DATABASE_URL, SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY,
   LESSA_SESSION_ENCRYPTION_KEY and the exact HTTPS LESSA_AUTH_ORIGIN via the
   worker secret store. Set LESSA_POSTGRES_SCHEMA=lessa,
   LESSA_POSTGRES_MIGRATE=false and LESSA_GOOGLE_AUTH=false for the initial
   rehearsal. Keep the CA readable by the worker and out of the archive. Keep
   provider credentials absent and use an unprivileged service account.
3. Supervise one worker using the extracted backend as its working directory and
   the venv Python with `-m pilot`. Install the ingress template in the nginx
   http context. Replace the hostname and certificate files and add approved
   tester or VPN egress CIDRs to the geo block. Keep health probes on loopback
   or use an approved source CIDR. If a proxy precedes nginx, restrict ingress
   to that proxy and configure trusted real-client address handling before
   adding CIDRs. Run `nginx -t` before reload.
4. Run tests from inside and outside the tester network. Retain route and
   response codes, UTC timestamps, browser/tool versions and sanitized
   screenshots. Remove cookie values, auth links, learner identifiers and
   WebSocket URLs that contain tickets. Roll back by switching the worker to
   the prior verified release and reloading the prior approved nginx config.
   Check database compatibility before rolling back code.

## Observable acceptance

| Check | Expected result |
| --- | --- |
| Public pages and preview from outside tester network | Landing and /demo/ work with their static assets. Play through the preview and verify zero API, WebSocket, Gemini Live or LiveAvatar traffic. |
| Access gate | From outside the tester network, /login/, /signup/, /verify/, /app/, /api/ and /ws/ return 403, including direct requests with fake forwarded IP headers. Test slashless account routes too. From approved tester egress, proceed to Lessa auth. |
| Routes and cookies | /health reports PostgreSQL. /app/ and an extensionless app deep link load on refresh. Missing asset returns 404. Login and protected REST operations respect the session. Inspect Secure, HttpOnly, SameSite and host-only cookies without saving their values. Wrong Host and wrong Origin must fail. |
| WSS and limits | Observe a 101 handshake from the exact HTTPS origin for a logged-in learner. Require rejection without a session and with a foreign origin. From an approved source use bounded test traffic to check the 1 MiB HTTP body limit, HTTP rate 429, concurrent connection 429 and recovery after limits clear. |
| Adaptive journey | With synthetic learner A, sign in, onboard, select Mathematics, answer incorrectly, open targeted practice, answer correctly and confirm updated evidence. Sign out and back in, refresh, reconnect and restore classroom, transcript and board. Learner B cannot open A’s profile, assessment, thread, board or lesson socket. |
| Failure and recovery | Disconnect during a scripted lesson, reconnect, and compare committed board and transcript. Repeat with a worker restart and with expired sessions. Expiry must block further REST and socket use. Verify a fresh worker reaches PostgreSQL before accepting traffic. Ensure a retried assessment creates one attempt. |
| Manual accessibility | Check keyboard order and focused controls from landing to classroom, actual screen-reader traversal and announcements for errors, equation and diagram descriptions, Chrome browser zoom at 200% and 400%, essential contrast, touch targets and reduced motion. Record browser, assistive technology, route, expected and observed behavior. |
| Identity providers | Follow [the auth runbook](../guides/authentication.md) with separately approved inboxes and OAuth identities. Check expired, malformed and replayed email links, generic account responses, Google cancel and repeat login, default student role, verified identity linking and wrong-account reauth. |

The existing Playwright suite targets the loopback provider fixture. Use it as
a local regression gate. Use a normal browser and Supabase test accounts for
the hosted journey.
