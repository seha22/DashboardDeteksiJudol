"""
Simple in-memory per-user rate limiter.

Uses a sliding window of timestamps stored in a dict.
This is intentionally simple — sufficient for a prototype.
In production, use Redis-backed rate limiting.
"""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, status

_windows: dict[int, deque] = defaultdict(deque)
_lock = Lock()

WINDOW_SECONDS = 60


def check_rate_limit(user_id: int, max_per_minute: int = 30) -> None:
    """Raise HTTP 429 if user has exceeded max_per_minute requests in the last 60 s."""
    now = time.monotonic()
    with _lock:
        window = _windows[user_id]
        # Remove timestamps older than the window
        while window and now - window[0] > WINDOW_SECONDS:
            window.popleft()
        if len(window) >= max_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit: maks {max_per_minute} scan per menit.",
            )
        window.append(now)
