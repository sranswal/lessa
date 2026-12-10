"""Release launcher for a single HTTPS ingress and a private FastAPI worker."""

import logging
import os
import sys
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

import uvicorn
from starlette.middleware.trustedhost import TrustedHostMiddleware

from front_door import FrontDoor, ROOT
from app.postgres import validate_verified_tls


def configure(*, live=False):
    origin = os.getenv("LESSA_AUTH_ORIGIN", "")
    try:
        url = urlsplit(origin)
        valid_origin = (
            url.scheme == "https" and url.hostname
            and origin == f"https://{url.netloc}"
            and not url.username and not url.password
            and url.hostname not in ("localhost", "127.0.0.1", "::1")
            and url.port in (None, 443)
        )
    except ValueError:
        valid_origin = False
    if not valid_origin:
        raise ValueError("Set LESSA_AUTH_ORIGIN to the canonical HTTPS pilot origin.")
    if not os.getenv("DATABASE_URL") or os.getenv("LESSA_DB_PATH"):
        raise ValueError("Set the dedicated PostgreSQL runtime DSN for the pilot.")
    validate_verified_tls(os.environ["DATABASE_URL"])
    if not all(os.getenv(name) for name in (
        "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY",
        "LESSA_SESSION_ENCRYPTION_KEY",
    )):
        raise ValueError("Configure the dedicated Supabase provider and session encryption.")
    if os.getenv("LESSA_POSTGRES_MIGRATE", "false") != "false":
        raise ValueError("Apply migrations with the separate migration connection before startup.")
    provider_keys = [
        name for name in ("GEMINI_API_KEY", "LIVEAVATAR_API_KEY") if os.getenv(name)
    ]
    if live:
        missing = [name for name in ("GEMINI_API_KEY", "LIVEAVATAR_API_KEY")
                   if not os.getenv(name, "").strip()]
        if missing:
            raise ValueError("Set live provider credentials: " + ", ".join(missing))
        if os.getenv("LIVEAVATAR_SANDBOX") not in ("true", "false"):
            raise ValueError("Set LIVEAVATAR_SANDBOX explicitly to true or false.")
    elif provider_keys:
        raise ValueError(
            "Teaching provider credentials must be absent from the scripted pilot. "
            "Remove these nonempty environment variables from the pilot service: "
            + ", ".join(provider_keys)
            + ". Keep provider credentials in a separate authorized live environment."
        )
    os.environ.update(
        PYTHON_DOTENV_DISABLED="1",
        LESSA_POSTGRES_MIGRATE="false",
        LESSA_POSTGRES_REQUIRE_VERIFY_FULL="true",
        LESSA_POSTGRES_RUNTIME_ROLE="lessa_runtime",
        LESSA_MANAGED_AUTH="true",
        LESSA_ALLOWED_ORIGINS=origin,
        LESSA_ALLOW_LEGACY_WS="false",
        LESSA_IDENTITY_FIXTURE="false",
        LESSA_TEACHER_STUDIO="false",
        LESSA_MANAGED_LIVE=str(live).lower(),
        DEMO_MODE=str(not live).lower(),
    )
    return url.hostname


def application(*, live=False):
    host = configure(live=live)
    for path in (ROOT / "web/out/index.html", ROOT / "flutter_client/build/web/index.html"):
        if not path.is_file():
            raise ValueError("The release is missing a frontend bundle.")
    from app.main import app

    start = app.router.lifespan_context

    @asynccontextmanager
    async def redacted_lifespan(active_app):
        try:
            async with start(active_app):
                yield
        except Exception:
            raise RuntimeError(
                "Pilot startup or shutdown failed. Check the project CA, hostname, "
                "runtime login, private schema and Supabase configuration."
            ) from None

    app.router.lifespan_context = redacted_lifespan
    return TrustedHostMiddleware(FrontDoor(app), allowed_hosts=[host], www_redirect=False)


def main():
    try:
        app = application()
    except ValueError as error:
        sys.exit(str(error))
    # Keep startup diagnostics actionable without dumping backend paths or credentials.
    logging.getLogger("psycopg.pool").setLevel(logging.CRITICAL)
    uvicorn.run(
        app, host="127.0.0.1", port=18765, workers=1, access_log=False,
        log_level="warning", forwarded_allow_ips="127.0.0.1",
        ws_max_size=1048576, ws_max_queue=16,
        timeout_keep_alive=5, timeout_graceful_shutdown=15,
    )


if __name__ == "__main__":
    main()
