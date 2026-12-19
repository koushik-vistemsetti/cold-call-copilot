import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class SlidingWindowRateLimiter:
    """In-memory sliding-window limiter keyed by string (user id or IP)."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: float) -> bool:
        now = time.monotonic()
        dq = self._hits[key]
        while dq and now - dq[0] > window_seconds:
            dq.popleft()
        if len(dq) >= limit:
            return False
        dq.append(now)
        return True

    def reset(self) -> None:
        self._hits.clear()


ai_limiter = SlidingWindowRateLimiter()


def rate_limit_ai(request: Request, user_id: str, limit: int, window: float = 60.0) -> None:
    key = f"ai:{user_id or request.client.host if request.client else 'anon'}"
    if not ai_limiter.check(key, limit, window):
        raise HTTPException(status_code=429, detail="AI rate limit exceeded")
