"""Simple in-memory rate limiter for login attempts.

Not a substitute for a distributed limiter in multi-instance production, but
sufficient for a single-school deployment. Keyed by client IP + identifier.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

from app.core.config import settings
from app.core.errors import RATE_LIMITED, AppError


class RateLimiter:
    def __init__(self, max_attempts: int, window_seconds: int) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        """Raise 429 if `key` exceeds the allowed attempts within the window."""
        now = time.monotonic()
        window = self._hits[key]
        while window and now - window[0] > self.window_seconds:
            window.popleft()
        if len(window) >= self.max_attempts:
            raise AppError(
                429,
                "Too many login attempts. Please try again later.",
                RATE_LIMITED,
            )
        window.append(now)

    def reset(self, key: str) -> None:
        self._hits.pop(key, None)


login_rate_limiter = RateLimiter(
    max_attempts=settings.LOGIN_RATE_LIMIT_ATTEMPTS,
    window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS,
)
