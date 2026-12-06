"""Lightweight, thread-safe request rate limiting.

The public deployment target is a single FastAPI process (or a small number of
processes behind a proxy). This module intentionally keeps rate-limit state in
process memory so it works without Redis or another paid dependency.

Limitations
-----------
* State is per process. With multiple workers the effective limit is
  ``configured_limit * worker_count``. For a multi-worker or multi-instance
  deployment, enforce the same limits at the proxy (nginx/Cloudflare) or add a
  shared store such as Redis. The API does not pretend that an in-process
  limiter is distributed.
* State is lost on restart. This is acceptable for abuse mitigation; it is not
  an accounting or billing mechanism.

The implementation is a sliding-window log: each bucket stores the monotonic
timestamps of accepted requests inside the current window. It is deterministic,
has no background threads, and prunes stale buckets as it goes.
"""

from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass
from threading import Lock
from typing import Callable, Deque, Dict, Optional, Tuple


@dataclass(frozen=True)
class RateLimitRule:
    """A named limit that applies to a window of ``window_seconds``."""

    name: str
    limit: int
    window_seconds: int

    def __post_init__(self) -> None:
        if self.limit <= 0:
            raise ValueError("limit must be positive")
        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be positive")


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    rule: RateLimitRule
    remaining: int
    reset_after: float


class SlidingWindowLimiter:
    """In-memory sliding-window limiter.

    ``check`` is O(1) amortised: expired timestamps are popped from the left of
    each deque. The bucket map is periodically pruned and capped so arbitrary
    client keys cannot grow memory without bound.
    """

    def __init__(
        self,
        *,
        max_buckets: int = 20_000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._buckets: Dict[Tuple[str, str], Deque[float]] = {}
        self._bucket_windows: Dict[Tuple[str, str], int] = {}
        self._lock = Lock()
        self._max_buckets = max(1, int(max_buckets))
        self._clock = clock
        self._checks = 0

    def check(
        self,
        key: str,
        rule: RateLimitRule,
        *,
        now: Optional[float] = None,
    ) -> RateLimitDecision:
        timestamp = self._clock() if now is None else now
        bucket_key = (rule.name, key)
        cutoff = timestamp - rule.window_seconds

        with self._lock:
            self._checks += 1
            if self._checks % 256 == 0:
                self._prune_locked(timestamp)

            bucket = self._buckets.get(bucket_key)
            if bucket is None:
                if len(self._buckets) >= self._max_buckets:
                    self._evict_oldest_locked()
                bucket = deque()
                self._buckets[bucket_key] = bucket
            # A rule name normally maps to one fixed window. If a caller reuses
            # the name with a longer window, keep the bucket until the longer
            # window has elapsed rather than pruning it too early.
            previous_window = self._bucket_windows.get(bucket_key, 0)
            self._bucket_windows[bucket_key] = max(previous_window, rule.window_seconds)

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= rule.limit:
                # The next slot opens when the oldest accepted request leaves
                # the window. ``max`` avoids returning a negative reset time if
                # a custom clock moves backwards.
                reset_after = max(0.0, (bucket[0] + rule.window_seconds) - timestamp)
                return RateLimitDecision(
                    allowed=False,
                    rule=rule,
                    remaining=0,
                    reset_after=reset_after,
                )

            bucket.append(timestamp)
            remaining = max(0, rule.limit - len(bucket))
            return RateLimitDecision(
                allowed=True,
                rule=rule,
                remaining=remaining,
                reset_after=float(rule.window_seconds),
            )

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
            self._bucket_windows.clear()
            self._checks = 0

    def bucket_count(self) -> int:
        with self._lock:
            return len(self._buckets)

    def _prune_locked(self, now: float) -> None:
        stale = [
            key
            for key, bucket in self._buckets.items()
            if not bucket
            or bucket[-1] <= now - self._bucket_windows.get(key, 1)
        ]
        for key in stale:
            self._buckets.pop(key, None)
            self._bucket_windows.pop(key, None)

    def _evict_oldest_locked(self) -> None:
        if not self._buckets:
            return
        oldest_key = min(
            self._buckets,
            key=lambda key: self._buckets[key][-1] if self._buckets[key] else float("-inf"),
        )
        self._buckets.pop(oldest_key, None)
        self._bucket_windows.pop(oldest_key, None)


AUTH_RULE_NAME = "auth"
WRITE_RULE_NAME = "write"
API_RULE_NAME = "api"
UPLOAD_RULE_NAME = "upload"
ADVISOR_RULE_NAME = "advisor"


def build_rules(
    *,
    auth_limit: int,
    auth_window_seconds: int,
    write_limit: int,
    write_window_seconds: int,
    api_limit: int,
    api_window_seconds: int,
    upload_limit: int,
    upload_window_seconds: int,
    advisor_limit: int,
    advisor_window_seconds: int,
) -> Dict[str, RateLimitRule]:
    """Builds the named rule table used by the HTTP middleware."""
    return {
        AUTH_RULE_NAME: RateLimitRule(AUTH_RULE_NAME, auth_limit, auth_window_seconds),
        WRITE_RULE_NAME: RateLimitRule(WRITE_RULE_NAME, write_limit, write_window_seconds),
        API_RULE_NAME: RateLimitRule(API_RULE_NAME, api_limit, api_window_seconds),
        UPLOAD_RULE_NAME: RateLimitRule(UPLOAD_RULE_NAME, upload_limit, upload_window_seconds),
        ADVISOR_RULE_NAME: RateLimitRule(ADVISOR_RULE_NAME, advisor_limit, advisor_window_seconds),
    }


def retry_after_seconds(reset_after: float) -> int:
    """HTTP Retry-After is an integer number of seconds, rounded up."""
    return max(1, int(math.ceil(reset_after)))
