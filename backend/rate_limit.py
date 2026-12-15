"""
Small in-process rate limiter.

Why: password login, registration and chat are the expensive or attackable
endpoints. A simple sliding window per client and bucket stops fast repeated
requests from one address.

Limits:
- In memory and per process. With several worker processes each worker has its
  own counts. For a large public deployment, use a shared store such as Redis.
- The client address comes from the socket unless TRUSTCHECK_TRUST_PROXY=1 is
  set, in which case the first X-Forwarded-For value is used. Only enable that
  behind a trusted reverse proxy that sets the header.
"""

import os
import threading
import time
from collections import defaultdict, deque

_LOCK = threading.Lock()
_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def _env_int(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, str(default))))
    except ValueError:
        return default


def limit_for(bucket: str) -> tuple[int, int]:
    """Return (max_requests, window_seconds) for a bucket."""
    if bucket == "auth":
        return _env_int("TRUSTCHECK_RATE_LIMIT_AUTH", 60), 60
    if bucket == "chat":
        return _env_int("TRUSTCHECK_RATE_LIMIT_CHAT", 180), 60
    return _env_int("TRUSTCHECK_RATE_LIMIT_API", 600), 60


def client_key(request) -> str:
    if os.environ.get("TRUSTCHECK_TRUST_PROXY", "0") == "1":
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check(bucket: str, client: str) -> tuple[bool, int]:
    """Record one request. Return (allowed, retry_after_seconds)."""
    limit, window = limit_for(bucket)
    now = time.monotonic()
    key = (bucket, client)
    with _LOCK:
        queue = _BUCKETS[key]
        while queue and now - queue[0] >= window:
            queue.popleft()
        if len(queue) >= limit:
            retry_after = max(1, int(window - (now - queue[0])) + 1)
            return False, retry_after
        queue.append(now)
        return True, 0


def reset() -> None:
    """Clear all counters (used by tests)."""
    with _LOCK:
        _BUCKETS.clear()
