"""The application factory, the origin check and the server.

FastAPI is imported only by code that imports this module (API-1, LIB-5). A route of a
capability lives in the capability.
"""

from __future__ import annotations

import contextlib
import ipaddress
from importlib.metadata import entry_points
from typing import Any
from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse

from . import console
from .errors import ToolError
from .host import Host

ROUTER_GROUP = "stdkit.routers"
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
_DEFAULT_ERROR_STATUS = 400


class _SameOrigin:
    """Refuse a request that changes state and comes from another origin (API-33).

    A plain ASGI class, so that a stream passes through it unchanged (API-24).
    """

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] == "http" and scope["method"] not in _SAFE_METHODS:
            # latin-1 reads every byte: a header with a byte outside UTF-8 is no crash.
            headers = {
                key.decode("latin-1").lower(): value.decode("latin-1")
                for key, value in scope["headers"]
            }
            origin = headers.get("origin")
            cross = origin is not None and urlsplit(origin).netloc != headers.get("host")
            if cross or headers.get("sec-fetch-site") == "cross-site":
                detail = f"Request failed: origin {origin} is not allowed."
                response = JSONResponse({"detail": detail}, status_code=403)
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


def installed_routers() -> dict[str, APIRouter]:
    found: dict[str, APIRouter] = {}
    for entry in entry_points(group=ROUTER_GROUP):
        try:
            found[entry.name] = entry.load()
        except Exception as e:  # noqa: BLE001 - any fault of a foreign module (CAP-31)
            console.warning(f"Mounting the API of {entry.name} failed: {e}.")
    return found


def create_app(host: Host, *, routers: dict[str, APIRouter] | None = None) -> FastAPI:
    app = FastAPI(
        title=host.name,
        version=host.version,
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.host = host
    app.add_middleware(_SameOrigin)

    @app.exception_handler(ToolError)
    async def tool_error(_: Request, error: ToolError) -> JSONResponse:
        status = getattr(error, "status_code", _DEFAULT_ERROR_STATUS)
        return JSONResponse({"detail": str(error)}, status_code=status)

    mounted = installed_routers() if routers is None else routers
    for name, router in mounted.items():
        app.include_router(router, prefix=f"/api/v1/{name}", tags=[name])
    return app


def _is_loopback(address: str) -> bool:
    if address == "localhost":
        return True
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False


def serve(
    app: FastAPI,
    *,
    address: str = "127.0.0.1",
    port: int,
    beside_tui: bool = False,
    access_log: bool = True,
) -> None:
    """Run the server until it stops. Beside a TUI, call this from a worker thread.

    `access_log=False` keeps uvicorn from writing a line per request, with the client's
    address, for a server whose clients' addresses must not be logged.
    """
    import uvicorn

    if _is_loopback(address):
        console.info(f"Listening on http://{address}:{port}.")
    else:
        console.warning(f"Listening on http://{address}:{port}. Other machines can connect.")
    config = uvicorn.Config(
        app,
        host=address,
        port=port,
        log_config=None if beside_tui else uvicorn.config.LOGGING_CONFIG,
        access_log=access_log and not beside_tui,
    )
    server = uvicorn.Server(config)
    if beside_tui:
        # The interface owns the terminal and SIGINT (TUI-58).
        server.capture_signals = contextlib.nullcontext
    server.run()
