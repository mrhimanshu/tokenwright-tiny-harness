"""Sliding-window, per-user rate limiter."""

from collections import deque
from threading import Lock

_ADMIN_PREFIX = "admin:"


class RateLimiter:
    """Allow each user at most `limit` requests per `window` seconds.

    User ids are case-insensitive. Ids starting with "admin:" are unlimited
    and never tracked. Only allowed requests use up a user's budget.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = window
        self._history: dict[str, deque[float]] = {}
        self._last_seen: dict[str, float] = {}
        self._lock = Lock()

    def allow(self, user: str, now: float) -> bool:
        """Return True and record the request if the user is within budget."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return True
        with self._lock:
            history = self._prune(key, now)
            if len(history) >= self._limit:
                return False
            history.append(now)
            return True

    def remaining(self, user: str, now: float) -> int:
        """Return how many requests are allowed now, or -1 for unlimited."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return -1
        with self._lock:
            return self._limit - len(self._prune(key, now))

    def reset(self, user: str) -> None:
        """Forget everything about one user."""
        key = user.casefold()
        with self._lock:
            self._history.pop(key, None)
            self._last_seen.pop(key, None)

    def _prune(self, key: str, now: float) -> deque[float]:
        """Check time order, drop expired requests and return the history.

        The caller must hold the lock.
        """
        last = self._last_seen.get(key)
        if last is not None and now < last:
            raise ValueError("time went backwards for this user")
        self._last_seen[key] = now

        history = self._history.setdefault(key, deque())
        while history and history[0] + self._window <= now:
            history.popleft()
        return history
