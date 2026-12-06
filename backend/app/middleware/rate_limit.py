"""HTTP middleware for request rate limiting and defensive response headers.

Rate limiting is applied only to API routes (not ``/docs`` static assets or
``OPTIONS`` pre-flight requests). Authentication, uploads and the LLM-backed
advisor get their own buckets; everything else shares the general API bucket.

See ``app.services.rate_limit`` for the storage model and its limitations.
"""

from __future__ import annotations

import ipaddress
import logging
from typing import Dict, Iterable, Optional, Set

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.config import Settings, get_settings
from app.services.rate_limit import (
    ADVISOR_RULE_NAME,
    API_RULE_NAME,
    AUTH_RULE_NAME,
    UPLOAD_RULE_NAME,
    WRITE_RULE_NAME,
    RateLimitRule,
    SlidingWindowLimiter,
    build_rules,
    retry_after_seconds,
)

logger = logging.getLogger(__name__)

AUTH_PATHS = frozenset({"/auth/login", "/auth/register"})
UPLOAD_PATHS = frozenset({"/resume/upload"})
ADVISOR_PATHS = frozenset({"/intelligence/ask"})
#: Routes that mutate data but are not uploads/advisor calls.
WRITE_PREFIXES = (
    "/profile",
    "/resume",
    "/roadmap",
    "/assessments",
    "/mentorship",
    "/verification",
)

RATE_LIMIT_EXEMPT_PREFIXES = (
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/metrics",
)


def _parse_networks(values: Iterable[str]) -> Set[ipaddress._BaseNetwork]:
    networks: Set[ipaddress._BaseNetwork] = set()
    for value in values:
        raw = str(value or "").strip()
        if not raw:
            continue
        try:
            networks.add(ipaddress.ip_network(raw, strict=False))
        except ValueError:
            logger.warning("Ignoring invalid TRUSTED_PROXY_IPS entry %r", raw)
    return networks


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Applies named sliding-window limits and adds a 429 JSON response."""

    def __init__(
        self,
        app,
        *,
        enabled: Optional[bool] = None,
        rules: Optional[Dict[str, RateLimitRule]] = None,
        limiter: Optional[SlidingWindowLimiter] = None,
        trust_proxy_headers: Optional[bool] = None,
        trusted_proxies: Optional[Iterable[str]] = None,
    ) -> None:
        super().__init__(app)
        settings = get_settings()
        self.enabled = settings.RATE_LIMIT_ENABLED if enabled is None else bool(enabled)
        self.rules = rules or build_rules(
            auth_limit=settings.RATE_LIMIT_AUTH_LIMIT,
            auth_window_seconds=settings.RATE_LIMIT_AUTH_WINDOW_SECONDS,
            write_limit=settings.RATE_LIMIT_WRITE_LIMIT,
            write_window_seconds=settings.RATE_LIMIT_WRITE_WINDOW_SECONDS,
            api_limit=settings.RATE_LIMIT_API_LIMIT,
            api_window_seconds=settings.RATE_LIMIT_API_WINDOW_SECONDS,
            upload_limit=settings.RATE_LIMIT_UPLOAD_LIMIT,
            upload_window_seconds=settings.RATE_LIMIT_UPLOAD_WINDOW_SECONDS,
            advisor_limit=settings.RATE_LIMIT_ADVISOR_LIMIT,
            advisor_window_seconds=settings.RATE_LIMIT_ADVISOR_WINDOW_SECONDS,
        )
        self.limiter = limiter or SlidingWindowLimiter()
        self.trust_proxy_headers = (
            settings.TRUST_PROXY_HEADERS
            if trust_proxy_headers is None
            else bool(trust_proxy_headers)
        )
        self._trusted_proxies = _parse_networks(
            trusted_proxies if trusted_proxies is not None else settings.TRUSTED_PROXY_IPS
        )

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method == "OPTIONS" or not self.enabled:
            return await call_next(request)

        path = request.url.path or "/"
        if any(path.startswith(prefix) for prefix in RATE_LIMIT_EXEMPT_PREFIXES):
            return await call_next(request)

        rule = self._select_rule(path)
        if rule is None:
            return await call_next(request)

        decision = self.limiter.check(self._client_key(request), rule)
        if not decision.allowed:
            seconds = retry_after_seconds(decision.reset_after)
            return JSONResponse(
                status_code=429,
                content={
                    "detail": (
                        "Too many requests. Please wait before trying again."
                    )
                },
                headers={
                    "Retry-After": str(seconds),
                    "X-RateLimit-Limit": str(rule.limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(seconds),
                },
            )

        response = await call_next(request)
        response.headers.setdefault("X-RateLimit-Limit", str(rule.limit))
        response.headers.setdefault("X-RateLimit-Remaining", str(decision.remaining))
        return response

    def _select_rule(self, path: str) -> Optional[RateLimitRule]:
        if path in AUTH_PATHS:
            return self.rules[AUTH_RULE_NAME]
        if path in UPLOAD_PATHS:
            return self.rules[UPLOAD_RULE_NAME]
        if path in ADVISOR_PATHS:
            return self.rules[ADVISOR_RULE_NAME]
        if any(path.startswith(prefix) for prefix in WRITE_PREFIXES):
            return self.rules[WRITE_RULE_NAME]
        if path.startswith("/career") or path.startswith("/graph") or path.startswith("/alumni"):
            return self.rules[API_RULE_NAME]
        return None

    def _client_key(self, request: Request) -> str:
        remote = request.client.host if request.client else "unknown"
        if not self.trust_proxy_headers:
            return remote

        try:
            remote_ip = ipaddress.ip_address(remote)
        except ValueError:
            return remote
        if not any(remote_ip in network for network in self._trusted_proxies):
            return remote

        forwarded = request.headers.get("x-forwarded-for")
        if not forwarded:
            return remote

        # X-Forwarded-For is a comma-separated chain. Walk from the nearest hop
        # to the farthest and return the first address that is not a trusted
        # proxy. This ignores client-supplied left-most entries, which an
        # appending proxy such as nginx ($proxy_add_x_forwarded_for) preserves.
        # Malformed chains collapse to the direct peer instead of becoming
        # attacker-chosen bucket keys.
        chain = [entry.strip() for entry in forwarded.split(",") if entry.strip()]
        for candidate in reversed(chain):
            try:
                candidate_ip = ipaddress.ip_address(candidate)
            except ValueError:
                return remote
            if not any(candidate_ip in network for network in self._trusted_proxies):
                return str(candidate_ip)
        # Every hop is a trusted proxy; fall back to the farthest valid address.
        try:
            return str(ipaddress.ip_address(chain[0]))
        except ValueError:
            return remote


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds conservative security headers to every response.

    A strict Content-Security-Policy is intentionally not set here because
    ``/docs`` loads Swagger UI assets; ``frame-ancestors 'none'`` is safe for
    both HTML and JSON. HSTS is only sent in production, where HTTPS is
    expected at the edge.
    """

    def __init__(self, app, *, production: Optional[bool] = None) -> None:
        super().__init__(app)
        settings: Settings = get_settings()
        self.production = (
            settings.ENVIRONMENT.strip().lower() in {"production", "prod"}
            if production is None
            else bool(production)
        )

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Content-Security-Policy", "frame-ancestors 'none'")
        if self.production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response
