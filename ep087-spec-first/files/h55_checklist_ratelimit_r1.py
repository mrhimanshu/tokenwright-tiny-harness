import math
from collections import deque

_ADMIN_PREFIX = "admin:"


class RateLimiter:
    """Per-user sliding-window rate limiter.

    Timestamps are supplied by the caller, so behaviour is deterministic.
    A request at time t counts against requests in the half-open interval
    (now - window, now]; a request exactly `window` seconds old has expired.
    Only allowed requests are recorded.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must be non-negative")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = float(window)
        self._history: dict[str, deque] = {}   # key -> timestamps of allowed requests
        self._last_seen: dict[str, float] = {}  # key -> last `now` observed for that user

    # ----- internal helpers -------------------------------------------------

    @staticmethod
    def _key(user: str) -> str:
        return user.casefold()

    @staticmethod
    def _is_admin(key: str) -> bool:
        return key.startswith(_ADMIN_PREFIX)

    @staticmethod
    def _validate_now(now: float) -> None:
        if math.isnan(now):
            raise ValueError("now must be a real number, not NaN")

    def _check_time(self, key: str, now: float) -> None:
        last = self._last_seen.get(key)
        if last is not None and now < last:
            raise ValueError(
                f"time went backwards for user {key!r}: {now} < {last}"
            )
        self._last_seen[key] = now

    def _prune(self, q: deque, now: float) -> None:
        # Drop entries that are at least `window` seconds old.
        while q and now - q[0] >= self._window:
            q.popleft()

    # ----- public API -------------------------------------------------------

    def allow(self, user: str, now: float) -> bool:
        self._validate_now(now)
        key = self._key(user)
        if self._is_admin(key):
            return True

        self._check_time(key, now)
        q = self._history.setdefault(key, deque())
        self._prune(q, now)

        if len(q) >= self._limit:
            return False
        q.append(now)
        return True

    def remaining(self, user: str, now: float) -> int:
        self._validate_now(now)
        key = self._key(user)
        if self._is_admin(key):
            return -1

        self._check_time(key, now)
        q = self._history.get(key)
        if q is None:
            return self._limit
        self._prune(q, now)
        return max(0, self._limit - len(q))

    def reset(self, user: str) -> None:
        key = self._key(user)
        self._history.pop(key, None)
        self._last_seen.pop(key, None)
