"""Sliding-window rate limiter."""

import threading
from collections import deque
from decimal import Decimal

_ADMIN_PREFIX = "admin:"


def _expired(timestamp: float, now: float, window: float) -> bool:
    """Return True if a request made at `timestamp` is at least `window` old."""
    # Binary floats can put an exact boundary slightly on the wrong side
    # (0.3 - 0.1 < 0.2), so also compare the values as written in decimal.
    return (
        timestamp + window <= now
        or Decimal(str(now)) - Decimal(str(timestamp)) >= Decimal(str(window))
    )


class RateLimiter:
    """Allow each user at most `limit` requests in any `window` seconds.

    User ids are case-insensitive. Ids starting with "admin:" are never
    limited or tracked. Only allowed requests count against a user.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = window
        self._history: dict[str, deque[float]] = {}
        self._last_seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def allow(self, user: str, now: float) -> bool:
        """Record and permit a request if the user has budget left."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return True

        with self._lock:
            history = self._advance(key, now)
            if len(history) >= self._limit:
                return False
            history.append(now)
            return True

    def remaining(self, user: str, now: float) -> int:
        """Return how many requests would be allowed now (-1 if unlimited)."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return -1

        with self._lock:
            return self._limit - len(self._advance(key, now))

    def reset(self, user: str) -> None:
        """Forget everything about one user, including their last call time."""
        key = user.casefold()
        with self._lock:
            self._history.pop(key, None)
            self._last_seen.pop(key, None)

    def _advance(self, key: str, now: float) -> deque[float]:
        """Move a user's clock to `now` and drop expired requests.

        The caller must hold the lock.
        """
        last = self._last_seen.get(key)
        if last is not None and now < last:
            raise ValueError("time went backwards for this user")
        self._last_seen[key] = now

        history = self._history.setdefault(key, deque())
        while history and _expired(history[0], now, self._window):
            history.popleft()
        return history
