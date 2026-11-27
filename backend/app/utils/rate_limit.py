"""
Lightweight in-memory sliding-window rate limiter for authentication endpoints.
Zero external dependencies required.
"""
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Deque, Dict


class FailedAttemptRateLimiter:
    """
    Tracks failed authentication attempts per client key inside a sliding time window.
    Prevents brute-force password guessing while allowing normal multi-user traffic.
    """

    def __init__(self, max_failures: int = 10, window_seconds: int = 60):
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, now: float) -> None:
        dq = self._failures[key]
        cutoff = now - self.window_seconds
        while dq and dq[0] < cutoff:
            dq.popleft()

    def is_blocked(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            self._prune(key, now)
            return len(self._failures[key]) >= self.max_failures

    def record_failure(self, key: str) -> int:
        now = time.monotonic()
        with self._lock:
            self._prune(key, now)
            self._failures[key].append(now)
            return len(self._failures[key])

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)


login_rate_limiter = FailedAttemptRateLimiter(max_failures=15, window_seconds=60)
