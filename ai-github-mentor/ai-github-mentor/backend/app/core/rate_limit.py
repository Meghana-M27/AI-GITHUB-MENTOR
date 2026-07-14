"""
Minimal in-memory sliding-window rate limiter.
Good enough for a single-instance Phase 1 deployment; swap for Redis if scaling out.
"""
import time
from collections import defaultdict
from fastapi import Request, HTTPException, status

from app.core.config import settings

_hits: dict[str, list[float]] = defaultdict(list)


def rate_limit(request: Request) -> None:
    client_key = request.client.host if request.client else "unknown"
    now = time.time()
    window_start = now - 60
    hits = [t for t in _hits[client_key] if t > window_start]
    hits.append(now)
    _hits[client_key] = hits
    if len(hits) > settings.RATE_LIMIT_PER_MINUTE:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Slow down and try again shortly.",
        )
