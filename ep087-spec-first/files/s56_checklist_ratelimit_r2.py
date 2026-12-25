"""Per-user sliding-window rate limiter."""

from collections import deque
from threading import Lock


class RateLimiter:
    """Allow each user at most `limit` requests per sliding `window` seconds.

    User ids are case-insensitive. Ids starting with "admin:" are unlimited
    and never tracked.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be positive")
        self.limit = limit
        self.window = window
        self._history: dict[str, deque[float]] = {}  # allowed requests only
        self._last_seen: dict[str, float] = {}
        self._lock = Lock()

    def allow(self, user: str, now: float) -> bool:
        """Record and permit the request if the user has budget left."""
        key = user.casefold()
        if self._is_admin(key):
            return True
        with self._lock:
            history = self._advance(key, now)
            if len(history) >= self.limit:
                return False
            history.append(now)
            return True

    def remaining(self, user: str, now: float) -> int:
        """Return how many requests are allowed right now (-1 if unlimited)."""
        key = user.casefold()
        if self._is_admin(key):
            return -1
        with self._lock:
            return self.limit - len(self._advance(key, now))

    def reset(self, user: str) -> None:
        """Forget everything about one user."""
        key = user.casefold()
        with self._lock:
            self._history.pop(key, None)
            self._last_seen.pop(key, None)

    @staticmethod
    def _is_admin(key: str) -> bool:
        return key.startswith("admin:")

    def _advance(self, key: str, now: float) -> deque[float]:
        """Check time order, expire old requests and return the user's history.

        The caller must hold the lock.
        """
        last = self._last_seen.get(key)
        if last is not None and now < last:
            raise ValueError("now must not go backwards for a user")
        self._last_seen[key] = now

        history = self._history.setdefault(key, deque())
        while history and now - history[0] >= self.window:
            history.popleft()
        return history
