"""Rate-limit and defensive-header regression tests."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.middleware.rate_limit import RateLimitMiddleware, SecurityHeadersMiddleware
from app.services.rate_limit import (
    RateLimitRule,
    SlidingWindowLimiter,
    build_rules,
    retry_after_seconds,
)


class FakeClock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _rules(auth_limit: int = 2, api_limit: int = 3) -> dict:
    return build_rules(
        auth_limit=auth_limit,
        auth_window_seconds=60,
        write_limit=5,
        write_window_seconds=60,
        api_limit=api_limit,
        api_window_seconds=60,
        upload_limit=1,
        upload_window_seconds=60,
        advisor_limit=1,
        advisor_window_seconds=60,
    )


def _make_app(*, trust_proxy_headers: bool = False, production: bool = False) -> FastAPI:
    app = FastAPI()
    app.add_middleware(
        RateLimitMiddleware,
        enabled=True,
        rules=_rules(),
        limiter=SlidingWindowLimiter(clock=FakeClock()),
        trust_proxy_headers=trust_proxy_headers,
        trusted_proxies=["127.0.0.1", "::1"],
    )
    app.add_middleware(SecurityHeadersMiddleware, production=production)

    @app.post("/auth/login")
    def login():
        return {"ok": True}

    @app.get("/career/occupations")
    def occupations():
        return {"ok": True}

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


# ---------------------------------------------------------------------------
# Limiter unit behaviour
# ---------------------------------------------------------------------------


def test_sliding_window_allows_limit_then_blocks():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(clock=clock)
    rule = RateLimitRule("test", limit=2, window_seconds=10)

    assert limiter.check("client", rule).allowed is True
    second = limiter.check("client", rule)
    assert second.allowed is True
    assert second.remaining == 0

    blocked = limiter.check("client", rule)
    assert blocked.allowed is False
    assert blocked.reset_after == 10.0
    assert retry_after_seconds(blocked.reset_after) == 10


def test_sliding_window_resets_after_oldest_request_expires():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(clock=clock)
    rule = RateLimitRule("test", limit=2, window_seconds=10)

    limiter.check("client", rule)
    clock.advance(4)
    limiter.check("client", rule)
    assert limiter.check("client", rule).allowed is False

    clock.advance(6)  # first request is now 10s old
    allowed = limiter.check("client", rule)
    assert allowed.allowed is True
    # The second request (t=4) is still inside the window, so this new request
    # fills the bucket again.
    assert allowed.remaining == 0
    assert limiter.check("client", rule).allowed is False


def test_sliding_window_is_scoped_per_client_and_rule():
    limiter = SlidingWindowLimiter(clock=FakeClock())
    rule = RateLimitRule("test", limit=1, window_seconds=60)

    assert limiter.check("a", rule).allowed is True
    assert limiter.check("a", rule).allowed is False
    assert limiter.check("b", rule).allowed is True

    other_rule = RateLimitRule("other", limit=1, window_seconds=60)
    assert limiter.check("a", other_rule).allowed is True


def test_bucket_map_is_capped():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(clock=clock, max_buckets=2)
    rule = RateLimitRule("test", limit=1, window_seconds=60)

    limiter.check("a", rule)
    clock.advance(1)
    limiter.check("b", rule)
    clock.advance(1)
    limiter.check("c", rule)

    assert limiter.bucket_count() <= 2


def test_pruning_short_windows_does_not_reset_long_window_buckets():
    clock = FakeClock()
    limiter = SlidingWindowLimiter(clock=clock)
    short = RateLimitRule("short", limit=1_000, window_seconds=10)
    long = RateLimitRule("long", limit=2, window_seconds=300)

    assert limiter.check("client", long).allowed is True
    assert limiter.check("client", long).allowed is True
    clock.advance(120)

    # Cross the periodic-prune threshold with a different, short-window rule.
    # The long-window bucket is still active and must not be discarded.
    for _ in range(256):
        limiter.check("client", short)

    assert limiter.check("client", long).allowed is False


# ---------------------------------------------------------------------------
# Middleware behaviour
# ---------------------------------------------------------------------------


def test_auth_endpoint_returns_429_with_retry_after_and_headers():
    client = TestClient(_make_app())

    assert client.post("/auth/login").status_code == 200
    assert client.post("/auth/login").status_code == 200

    blocked = client.post("/auth/login")
    assert blocked.status_code == 429
    assert "Too many requests" in blocked.json()["detail"]
    assert blocked.headers["Retry-After"] == "60"
    assert blocked.headers["X-RateLimit-Limit"] == "2"
    assert blocked.headers["X-RateLimit-Remaining"] == "0"
    assert blocked.headers["X-Content-Type-Options"] == "nosniff"


def test_rate_limited_responses_keep_cors_and_security_headers():
    app = FastAPI()
    app.add_middleware(
        RateLimitMiddleware,
        enabled=True,
        rules=_rules(),
        limiter=SlidingWindowLimiter(clock=FakeClock()),
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["https://app.example"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware, production=False)

    @app.post("/auth/login")
    def login():
        return {"ok": True}

    client = TestClient(app)
    headers = {"Origin": "https://app.example"}
    assert client.post("/auth/login", headers=headers).status_code == 200
    assert client.post("/auth/login", headers=headers).status_code == 200

    blocked = client.post("/auth/login", headers=headers)
    assert blocked.status_code == 429
    assert blocked.headers["Access-Control-Allow-Origin"] == "https://app.example"
    assert blocked.headers["X-Content-Type-Options"] == "nosniff"


def test_health_and_docs_are_exempt():
    client = TestClient(_make_app())
    for _ in range(10):
        assert client.get("/health").status_code == 200


def test_general_api_bucket_is_separate_from_auth_bucket():
    client = TestClient(_make_app())
    for _ in range(2):
        assert client.post("/auth/login").status_code == 200
    assert client.post("/auth/login").status_code == 429

    assert client.get("/career/occupations").status_code == 200


def test_forwarded_for_is_ignored_when_proxy_trust_is_disabled():
    client = TestClient(_make_app(trust_proxy_headers=False))
    headers = {"X-Forwarded-For": "203.0.113.9"}

    assert client.post("/auth/login", headers=headers).status_code == 200
    assert client.post("/auth/login", headers={"X-Forwarded-For": "203.0.113.10"}).status_code == 200
    assert client.post("/auth/login", headers={"X-Forwarded-For": "203.0.113.11"}).status_code == 429


def _request(*, client: str, forwarded: str | None = None) -> Request:
    headers = []
    if forwarded is not None:
        headers.append((b"x-forwarded-for", forwarded.encode("ascii")))
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "raw_path": b"/",
            "query_string": b"",
            "headers": headers,
            "client": (client, 50000),
            "server": ("testserver", 80),
            "scheme": "http",
        }
    )


def test_forwarded_for_is_used_only_for_a_trusted_proxy():
    middleware = RateLimitMiddleware(
        _make_app(),
        enabled=True,
        rules=_rules(),
        trust_proxy_headers=True,
        trusted_proxies=["127.0.0.1", "::1", "10.0.0.0/8"],
    )

    assert middleware._client_key(
        _request(client="127.0.0.1", forwarded="203.0.113.9")
    ) == "203.0.113.9"
    # The proxy appends its own hop. Trusted proxy hops are skipped, so the
    # nearest untrusted hop (the real client) wins.
    assert middleware._client_key(
        _request(client="127.0.0.1", forwarded="203.0.113.9, 10.0.0.2")
    ) == "203.0.113.9"
    # A client-supplied left-most entry must not override the address appended
    # by the trusted proxy.
    assert middleware._client_key(
        _request(client="127.0.0.1", forwarded="198.51.100.77, 203.0.113.9")
    ) == "203.0.113.9"
    # The direct peer is not a trusted proxy, so the header is ignored.
    assert middleware._client_key(
        _request(client="198.51.100.5", forwarded="203.0.113.9")
    ) == "198.51.100.5"
    # Malformed header values never become bucket keys.
    assert middleware._client_key(
        _request(client="127.0.0.1", forwarded="not-an-ip")
    ) == "127.0.0.1"

    untrusting = RateLimitMiddleware(
        _make_app(),
        enabled=True,
        rules=_rules(),
        trust_proxy_headers=False,
    )
    assert untrusting._client_key(
        _request(client="127.0.0.1", forwarded="203.0.113.9")
    ) == "127.0.0.1"


def test_security_headers_present_and_hsts_only_in_production():
    dev_client = TestClient(_make_app(production=False))
    response = dev_client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Content-Security-Policy"] == "frame-ancestors 'none'"
    assert "Strict-Transport-Security" not in response.headers

    prod_client = TestClient(_make_app(production=True))
    prod_response = prod_client.get("/health")
    assert prod_response.headers["Strict-Transport-Security"].startswith("max-age=")
