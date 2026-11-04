"""
A deliberately simple, in-memory sliding-window rate limiter.

Good enough to blunt naive abuse (a script hammering the upload endpoint)
on a single-process deployment. For a multi-process/multi-node deployment,
swap this out for a shared store (e.g. Redis) behind the same interface.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from app.core.exceptions import RateLimitExceededError


class RateLimiter:
    def __init__(self):
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit_per_minute: int) -> None:
        if limit_per_minute <= 0:
            return

        now = time.time()
        window_start = now - 60

        with self._lock:
            hits = self._hits[key]

            while hits and hits[0] < window_start:
                hits.popleft()

            if len(hits) >= limit_per_minute:
                raise RateLimitExceededError(
                    "You're doing that a bit too fast. Please wait a moment and try again."
                )

            hits.append(now)


limiter = RateLimiter()


def client_key(request) -> str:
    """Best-effort client identifier for rate limiting.

    Trusts X-Forwarded-For only as a hint (fine for this app's threat
    model); a production deployment behind a real proxy should pin this
    to the trusted proxy's forwarding header.
    """
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()

    client = getattr(request, "client", None)
    return client.host if client else "unknown"
