"""Sliding-window, per-user rate limiter."""

from collections import deque
from threading import Lock

_ADMIN_PREFIX = "admin:"


class RateLimiter:
    """Allow each user at most `limit` requests in any `window` seconds.

    User ids are case-insensitive. Ids starting with "admin:" are never
    limited or tracked.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = window
        self._requests: dict[str, deque[float]] = {}
        self._last_seen: dict[str, float] = {}
        self._lock = Lock()

    def allow(self, user: str, now: float) -> bool:
        """Record and permit a request if the user has budget left."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return True
        with self._lock:
            history = self._history(key, now)
            if len(history) < self._limit:
                history.append(now)
                return True
            return False

    def remaining(self, user: str, now: float) -> int:
        """Return how many requests would be allowed now (-1 if unlimited)."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return -1
        with self._lock:
            return self._limit - len(self._history(key, now))

    def reset(self, user: str) -> None:
        """Forget everything about one user."""
        key = user.casefold()
        with self._lock:
            self._requests.pop(key, None)
            self._last_seen.pop(key, None)

    def _history(self, key: str, now: float) -> deque[float]:
        """Validate `now`, drop expired requests and return the rest.

        The caller must hold the lock.
        """
        last = self._last_seen.get(key)
        if last is not None and now < last:
            raise ValueError("time went backwards for this user")
        self._last_seen[key] = now

        history = self._requests.setdefault(key, deque())
        while history and now - history[0] >= self._window:
            history.popleft()
        return history
