"""
In-memory, sliding-window thread-safe Rate Limiter for FastAPI.
Provides brute-force attack prevention, API throttling, and DDoS mitigation
without requiring external Redis infrastructure (ideal for Zoho Catalyst AppSail serverless containers).
"""
import threading
import time
from typing import Dict, List, Tuple
from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    def __init__(self, cleanup_interval_seconds: int = 300):
        self._lock = threading.Lock()
        self._records: Dict[str, List[float]] = {}
        self._last_cleanup = time.time()
        self._cleanup_interval = cleanup_interval_seconds

    def _cleanup(self, now: float):
        """Purge entries older than 1 hour to prevent memory leaks."""
        expired_cutoff = now - 3600
        keys_to_remove = []
        for k, timestamps in self._records.items():
            valid_ts = [t for t in timestamps if t > expired_cutoff]
            if not valid_ts:
                keys_to_remove.append(k)
            else:
                self._records[k] = valid_ts
        for k in keys_to_remove:
            del self._records[k]
        self._last_cleanup = now

    def is_allowed(self, key: str, max_requests: int, window_seconds: int) -> Tuple[bool, int]:
        """
        Evaluate if a request key is within rate limits.
        Returns (is_allowed, retry_after_seconds).
        """
        now = time.time()
        with self._lock:
            # Trigger periodic cleanup
            if now - self._last_cleanup > self._cleanup_interval:
                self._cleanup(now)

            timestamps = self._records.get(key, [])
            window_start = now - window_seconds
            # Keep only timestamps within window
            timestamps = [t for t in timestamps if t > window_start]

            if len(timestamps) >= max_requests:
                earliest = timestamps[0]
                retry_after = max(1, int(window_seconds - (now - earliest)))
                self._records[key] = timestamps
                return False, retry_after

            timestamps.append(now)
            self._records[key] = timestamps
            return True, 0

    def reset_key(self, key: str):
        """Resets the rate limit history for a key (e.g. after successful login)."""
        with self._lock:
            if key in self._records:
                del self._records[key]


# Global instance
rate_limiter = SlidingWindowRateLimiter()


def get_client_ip(request: Request) -> str:
    """Extracts client IP, respecting X-Forwarded-For if behind reverse proxy/Cloudflare."""
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    cf_connecting_ip = request.headers.get("CF-Connecting-IP")
    if cf_connecting_ip:
        return cf_connecting_ip.strip()
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def enforce_rate_limit(
    request: Request,
    key_prefix: str,
    max_requests: int,
    window_seconds: int,
    identifier: str = ""
):
    """
    Enforces rate limit on a request.
    Raises HTTPException(429) if exceeded.
    """
    ip = get_client_ip(request)
    composite_key = f"{key_prefix}:{ip}:{identifier}" if identifier else f"{key_prefix}:{ip}"
    allowed, retry_after = rate_limiter.is_allowed(composite_key, max_requests, window_seconds)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many requests. Please wait {retry_after} seconds before trying again.",
            headers={"Retry-After": str(retry_after)}
        )
