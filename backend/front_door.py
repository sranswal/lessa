"""Loopback-only integration preview for the static site and existing app."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.fernet import Fernet

import dotenv
import uvicorn
from starlette.middleware.exceptions import ExceptionMiddleware
from starlette.responses import FileResponse, PlainTextResponse, RedirectResponse
from starlette.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "http://127.0.0.1:18765"


class FrontDoor:
    def __init__(self, backend):
        self.backend = backend
        self.site = ExceptionMiddleware(StaticFiles(directory=ROOT / "web/out", html=True))
        self.flutter_root = ROOT / "flutter_client/build/web"
        self.flutter = ExceptionMiddleware(StaticFiles(directory=self.flutter_root, html=True))

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or path.startswith(("/api/", "/ws/")) or path in ("/api", "/ws", "/health"):
            await self.backend(scope, receive, send)
            return

        if path.startswith("/app/") or path == "/app":
            if scope["method"] not in ("GET", "HEAD"):
                response = PlainTextResponse("Method Not Allowed", status_code=405, headers={"Allow": "GET, HEAD"})
                await response(scope, receive, send)
                return
        if path == "/app":
            response = RedirectResponse("/app/", status_code=308)
        elif path.startswith("/app/"):
            tail = path.removeprefix("/app/")
            if not tail or not any("." in part for part in tail.split("/")):
                response = FileResponse(self.flutter_root / "index.html", headers={"Cache-Control": "no-store"})
            else:
                flutter_scope = {**scope, "root_path": scope.get("root_path", "") + "/app"}
                await self.flutter(flutter_scope, receive, send)
                return
        else:
            async def public_headers(message):
                if message["type"] == "http.response.start":
                    message.setdefault("headers", []).extend([
                        (b"permissions-policy", b"microphone=(), camera=(), geolocation=()"),
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"content-security-policy", b"object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'; connect-src 'self'"),
                    ])
                await send(message)

            await self.site(scope, receive, public_headers)
            return

        await response(scope, receive, send)


def main():
    if sys.argv[1:] not in ([], ['--identity'], ['--identity-fixture']):
        sys.exit('Use no argument for demo, --identity for isolated Supabase, or --identity-fixture for tests.')
    fixture = '--identity-fixture' in sys.argv
    managed = fixture or '--identity' in sys.argv
    site_index = ROOT / "web/out/index.html"
    flutter_index = ROOT / "flutter_client/build/web/index.html"
    if not site_index.is_file() or not flutter_index.is_file():
        sys.exit("Build the public site and Flutter application first. See docs/FRONT_DOOR.md.")
    if '<base href="/app/">' not in flutter_index.read_text(encoding="utf-8"):
        sys.exit("Flutter must be built with --base-href /app/. See docs/FRONT_DOOR.md.")

    # Ignore project dotenv files and replace all settings that can open providers
    # or select an existing database. The known password is synthetic and local.
    dotenv.load_dotenv = lambda *_args, **_kwargs: False
    with TemporaryDirectory(prefix="lessa-front-door-") as workspace:
        os.environ.update({
            "LESSA_DB_PATH": str(Path(workspace) / "demo.sqlite3"),
            "LESSA_ALLOWED_ORIGINS": ORIGIN,
            "LESSA_ALLOW_LEGACY_WS": "false",
            "DEMO_MODE": "true",
            "GEMINI_API_KEY": "",
            "LIVEAVATAR_API_KEY": "",
            "LESSA_TEACHER_STUDIO": "false",
            "LESSA_TEACHER_PASSWORD": "",
            "LESSA_DEMO_PASSWORD": "local-synthetic-only",
            "LESSA_MANAGED_AUTH": str(managed).lower(),
            "LESSA_AUTH_ORIGIN": ORIGIN,
            "LESSA_IDENTITY_FIXTURE": str(fixture).lower(),
        })
        if fixture:
            os.environ.update({
                'LESSA_SUPABASE_URL': 'http://127.0.0.1:54321',
                'LESSA_SUPABASE_PUBLISHABLE_KEY': 'local-fixture',
                'LESSA_SESSION_ENCRYPTION_KEY': Fernet.generate_key().decode(),
                'LESSA_GOOGLE_AUTH': 'false',
            })
        from app.main import app
        if fixture:
            sys.path.insert(0, str(Path(__file__).resolve().parent / 'tests'))
            from identity_fixture import FixtureProvider, install
            install(app, FixtureProvider())

        uvicorn.run(FrontDoor(app), host="127.0.0.1", port=18765, ws_max_size=1048576,
                    ws_max_queue=16, access_log=False)


if __name__ == "__main__":
    main()
