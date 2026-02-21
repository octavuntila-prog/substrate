"""
SUBSTRATE v2 — Rate Limiter
Protejează ecosistemul de abuz extern.

Strategia: token bucket per IP, cu limite diferite per endpoint type.
- Read endpoints (GET): generous — 60/min
- Write endpoints (POST signals): strict — 10/min
- Voice endpoints: very strict — 5/min (costly LLM calls)
"""
import time
from collections import defaultdict
from typing import Dict, Tuple
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware


class RateLimiter:
    """Token bucket rate limiter per IP + endpoint category."""

    def __init__(
        self,
        read_limit: int = 60,       # GET requests per minute
        write_limit: int = 10,      # POST signals per minute
        voice_limit: int = 5,       # Voice endpoints per minute
        window: int = 60,           # Window in seconds
    ):
        self.limits = {
            "read": read_limit,
            "write": write_limit,
            "voice": voice_limit,
        }
        self.window = window
        # {(ip, category): [(timestamp, ...]}
        self._requests: Dict[Tuple[str, str], list] = defaultdict(list)

    def _categorize(self, path: str, method: str) -> str:
        """Categorize request by risk level."""
        if method == "GET":
            return "read"
        if "/voice/" in path:
            return "voice"
        return "write"

    def _cleanup(self, key: Tuple[str, str], now: float):
        """Remove expired entries."""
        cutoff = now - self.window
        self._requests[key] = [t for t in self._requests[key] if t > cutoff]

    def check(self, ip: str, path: str, method: str) -> bool:
        """Returns True if request is allowed."""
        category = self._categorize(path, method)
        key = (ip, category)
        now = time.time()

        self._cleanup(key, now)

        limit = self.limits.get(category, 60)
        if len(self._requests[key]) >= limit:
            return False

        self._requests[key].append(now)
        return True

    def get_retry_after(self, ip: str, path: str, method: str) -> int:
        """Seconds until next request is allowed."""
        category = self._categorize(path, method)
        key = (ip, category)
        if not self._requests[key]:
            return 0
        oldest = min(self._requests[key])
        return max(0, int(self.window - (time.time() - oldest)))


class RateLimitMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware for rate limiting."""

    # Paths that bypass rate limiting
    BYPASS_PATHS = {"/health", "/api/state", "/ws"}

    def __init__(self, app, limiter: RateLimiter = None):
        super().__init__(app)
        self.limiter = limiter or RateLimiter()

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        method = request.method

        # Bypass health checks, state polling, and websockets
        if path in self.BYPASS_PATHS or path.startswith("/ws"):
            return await call_next(request)

        # Get client IP (behind Caddy proxy)
        ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        if not ip:
            ip = request.client.host if request.client else "unknown"

        if not self.limiter.check(ip, path, method):
            retry_after = self.limiter.get_retry_after(ip, path, method)
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "Rate limit exceeded",
                    "retry_after": retry_after,
                    "message": "Ecosistemul are nevoie de spațiu. Încearcă mai târziu.",
                },
                headers={"Retry-After": str(retry_after)},
            )

        return await call_next(request)
