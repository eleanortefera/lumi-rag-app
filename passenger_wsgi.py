"""The entry point for cPanel's "Setup Python App". It serves the built page and the API from one place."""

import os
from collections.abc import Callable, Iterable
from pathlib import Path

from a2wsgi import ASGIMiddleware
from fastapi import Request, Response
from fastapi.staticfiles import StaticFiles

from lumi.web import app

HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
        "font-src 'self' data:; connect-src 'self'; worker-src 'self' blob:; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'self' https://elcreates.com https://www.elcreates.com"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=()",
}


@app.middleware("http")
async def add_headers(request: Request, call_next: Callable) -> Response:
    response = await call_next(request)
    if not request.url.path.startswith("/api/docs"):
        response.headers.update(HEADERS)
    return response


app.mount("/", StaticFiles(directory=Path(__file__).parent / "dist", html=True))

_servers: dict[int, ASGIMiddleware] = {}


def application(environ: dict, start_response: Callable) -> Iterable[bytes]:
    """Start one server in each process, because the host may copy the process after loading this file."""
    server = _servers.get(os.getpid())
    if server is None:
        server = _servers.setdefault(os.getpid(), ASGIMiddleware(app))
    environ["HTTP_X_REAL_IP"] = environ.get("REMOTE_ADDR", "")
    return server(environ, start_response)
