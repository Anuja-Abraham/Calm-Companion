"""
Simple per-IP rate limiting (in-process). For production, prefer Redis + a shared limiter.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core import config


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Fixed-window style limit using deques of request timestamps.
    Rules: list of (method or "*", path prefix, max_hits, window_seconds).
    """

    def __init__(
        self,
        app: Callable,
        *,
        enabled: bool,
        rules: list[tuple[str, str, int, int]],
    ) -> None:
        super().__init__(app)
        self.enabled = enabled
        self.rules = rules
        self._hits: dict[tuple[str, str, str], deque[float]] = defaultdict(deque)

    def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not self.enabled:
            return call_next(request)

        path = request.url.path
        if path in ("/health", "/docs", "/redoc", "/openapi.json") or path.startswith("/docs/"):
            return call_next(request)

        method = request.method.upper()
        ip = _client_ip(request)
        now = time.monotonic()

        for rule_method, prefix, limit, window in self.rules:
            if not path.startswith(prefix):
                continue
            if rule_method != "*" and rule_method != method:
                continue
            key = (ip, method, prefix)
            dq = self._hits[key]
            while dq and now - dq[0] > window:
                dq.popleft()
            if len(dq) >= limit:
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Too many requests. Please slow down for a moment.",
                        "retry_after_seconds": int(max(1, window - (now - dq[0]) if dq else window)),
                    },
                )
            dq.append(now)
            break

        return call_next(request)


def default_rules() -> list[tuple[str, str, int, int]]:
    """method, path_prefix, max_requests, window_seconds."""
    return [
        ("POST", "/auth/login", config.RATE_LIMIT_AUTH_LOGIN_PER_MINUTE, 60),
        ("POST", "/auth/register", config.RATE_LIMIT_AUTH_REGISTER_PER_HOUR, 3600),
        ("POST", "/sentiment", config.RATE_LIMIT_SENTIMENT_PER_MINUTE, 60),
        ("POST", "/spiritual", config.RATE_LIMIT_SPIRITUAL_PER_MINUTE, 60),
        ("POST", "/music/recommend", config.RATE_LIMIT_MUSIC_PER_MINUTE, 60),
        ("POST", "/journal", config.RATE_LIMIT_JOURNAL_PER_MINUTE, 60),
        ("POST", "/chat", config.RATE_LIMIT_CHAT_PER_MINUTE, 60),
        ("GET", "/sentiment/profile", 120, 60),
        ("GET", "/worksheets/suggestions", 60, 60),
        ("GET", "/chat/threads", 120, 60),
        ("GET", "/memory", 200, 60),
        ("POST", "/memory", 25, 60),
        ("POST", "/worksheet-ai", config.RATE_LIMIT_WORKSHEET_AI_PER_MINUTE, 60),
    ]
