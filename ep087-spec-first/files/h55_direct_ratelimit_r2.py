import math
from collections import deque

_ADMIN_PREFIX = "admin:"


class RateLimiter:
    """
    Per-user sliding-window rate limiter.

    - A request at time t counts against requests in the half-open interval
      (t - window, t]. A request exactly `window` seconds old has expired.
    - Only allowed requests are recorded; denied requests do not consume budget.
    - User ids are case-insensitive (compared via casefold()).
    - Ids starting with "admin:" are never limited and never tracked.
    - Passing a `now` earlier than the last call for the same user raises ValueError.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must be non-negative")
        if not (window > 0):  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = float(window)
        self._events: dict[str, deque[float]] = {}
        self._last_seen: dict[str, float] = {}

    @staticmethod
    def _key(user: str) -> str:
        return user.casefold()

    @staticmethod
    def _is_admin(key: str) -> bool:
        return key.startswith(_ADMIN_PREFIX)

    def _check_time(self, key: str, now: float) -> None:
        if math.isnan(now):
            raise ValueError("now must not be NaN")
        last = self._last_seen.get(key)
        if last is not None and now < last:
            raise ValueError(
                f"time went backwards for user {key!r}: {now} < {last}"
            )
        self._last_seen[key] = now

    def _prune(self, events: deque[float], now: float) -> None:
        # Drop timestamps that are at least `window` seconds old.
        while events and now - events[0] >= self._window:
            events.popleft()

    def allow(self, user: str, now: float) -> bool:
        key = self._key(user)
        if self._is_admin(key):
            return True

        self._check_time(key, now)
        events = self._events.setdefault(key, deque())
        self._prune(events, now)

        if len(events) < self._limit:
            events.append(now)
            return True
        return False

    def remaining(self, user: str, now: float) -> int:
        key = self._key(user)
        if self._is_admin(key):
            return -1

        self._check_time(key, now)
        events = self._events.get(key)
        if events is None:
            return self._limit
        self._prune(events, now)
        return max(0, self._limit - len(events))

    def reset(self, user: str) -> None:
        key = self._key(user)
        self._events.pop(key, None)
        self._last_seen.pop(key, None)
