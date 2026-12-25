import math
from collections import deque


class RateLimiter:
    """
    Per-user sliding-window rate limiter.

    - A request at time t counts against requests in the last `window` seconds.
      A request exactly `window` seconds old has expired.
    - Only allowed requests are recorded; denied requests do not count.
    - User ids are case-insensitive.
    - Ids starting with "admin:" are never limited and are not tracked.
    - Passing a `now` earlier than the last call for the same user raises ValueError.
    """

    ADMIN_PREFIX = "admin:"

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must be non-negative")
        if not (window > 0):  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = int(limit)
        self._window = float(window)
        self._history: dict[str, deque] = {}   # key -> timestamps of allowed requests
        self._last_seen: dict[str, float] = {}  # key -> most recent `now` passed for this user

    @staticmethod
    def _key(user: str) -> str:
        return user.casefold()

    @classmethod
    def _is_admin(cls, key: str) -> bool:
        return key.startswith(cls.ADMIN_PREFIX)

    def _check_time(self, key: str, now: float) -> None:
        if not math.isfinite(now):
            raise ValueError("now must be a finite number")
        last = self._last_seen.get(key)
        if last is not None and now < last:
            raise ValueError(
                f"time went backwards for user {key!r}: {now} < {last}"
            )

    def _prune(self, q: deque, now: float) -> None:
        # Drop timestamps that are at least `window` seconds old.
        while q and now - q[0] >= self._window:
            q.popleft()

    def allow(self, user: str, now: float) -> bool:
        key = self._key(user)
        if self._is_admin(key):
            return True

        self._check_time(key, now)
        self._last_seen[key] = now

        q = self._history.setdefault(key, deque())
        self._prune(q, now)

        if len(q) < self._limit:
            q.append(now)
            return True
        return False

    def remaining(self, user: str, now: float) -> int:
        key = self._key(user)
        if self._is_admin(key):
            return -1

        self._check_time(key, now)
        self._last_seen[key] = now

        q = self._history.get(key)
        if q is None:
            return self._limit
        self._prune(q, now)
        return max(0, self._limit - len(q))

    def reset(self, user: str) -> None:
        key = self._key(user)
        self._history.pop(key, None)
        self._last_seen.pop(key, None)
