import math
from collections import deque

_ADMIN_PREFIX = "admin:"


class RateLimiter:
    """Per-user sliding-window rate limiter.

    - A request at time t counts against requests in the window (t - window, t].
      A request exactly `window` seconds old has expired.
    - Only allowed requests are recorded.
    - User ids are case-insensitive (casefold).
    - Ids starting with "admin:" are unlimited and untracked.
    - `now` is supplied by the caller and must not go backwards per user.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must be >= 0")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be > 0")
        self._limit = int(limit)
        self._window = float(window)
        self._history: dict[str, deque[float]] = {}
        self._last_now: dict[str, float] = {}

    @staticmethod
    def _key(user: str) -> str:
        return user.casefold()

    @staticmethod
    def _is_admin(key: str) -> bool:
        return key.startswith(_ADMIN_PREFIX)

    def _advance(self, key: str, now: float) -> deque:
        """Validate `now`, drop expired entries, and return the user's history.

        Raises ValueError before modifying any state if `now` is invalid
        or goes backwards for this user.
        """
        if not math.isfinite(now):
            raise ValueError("now must be a finite number")
        last = self._last_now.get(key)
        if last is not None and now < last:
            raise ValueError(
                f"now ({now}) is earlier than the last call for this user ({last})"
            )
        self._last_now[key] = now

        dq = self._history.setdefault(key, deque())
        while dq and now - dq[0] >= self._window:
            dq.popleft()
        return dq

    def allow(self, user: str, now: float) -> bool:
        key = self._key(user)
        if self._is_admin(key):
            return True
        dq = self._advance(key, now)
        if len(dq) < self._limit:
            dq.append(now)
            return True
        return False

    def remaining(self, user: str, now: float) -> int:
        key = self._key(user)
        if self._is_admin(key):
            return -1
        dq = self._advance(key, now)
        return max(0, self._limit - len(dq))

    def reset(self, user: str) -> None:
        key = self._key(user)
        self._history.pop(key, None)
        self._last_now.pop(key, None)
