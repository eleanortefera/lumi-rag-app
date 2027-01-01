"""Keeps one visitor, or another website, from using up the free AI limit."""

import time
from collections import defaultdict, deque
from urllib.parse import urlsplit

from fastapi import HTTPException, Request

PER_MINUTE = 12
WINDOW = 60.0

_visits: dict[str, deque[float]] = defaultdict(deque)


def check_visitor(request: Request) -> None:
    """Each server copy counts on its own, so this is a light limit, not a wall."""
    origin = urlsplit(request.headers.get("origin", "")).netloc
    host = request.headers.get("x-forwarded-host") or request.headers.get("host")
    if not origin or origin != host:
        raise HTTPException(403, "not_allowed")

    now = time.monotonic()
    for visitor in [key for key, times in _visits.items() if now - times[-1] > WINDOW]:
        del _visits[visitor]

    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    visitor = request.headers.get("x-real-ip") or forwarded or (request.client.host if request.client else "unknown")
    times = _visits[visitor]
    while times and now - times[0] > WINDOW:
        times.popleft()
    if len(times) >= PER_MINUTE:
        raise HTTPException(429, "slow_down")
    times.append(now)
