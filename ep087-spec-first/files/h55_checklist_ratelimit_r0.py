import math
from collections import deque

_ADMIN_PREFIX = "admin:"


class RateLimiter:
    """Sliding-window rate limiter with per-user budgets.

    Only allowed requests are recorded. Denied requests do not consume budget.
    User ids are case-insensitive. Ids starting with "admin:" are never limited
    and are not tracked. Timestamps are supplied by the caller, and each user's
    timestamps must be non-decreasing.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must be non-negative")
        if not (window > 0):  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = window
        self._history: dict[str, deque[float]] = {}
        self._last_now: dict[str, float] = {}

    @staticmethod
    def _key(user: str) -> str:
        return user.casefold()

    @staticmethod
    def _is_admin(key: str) -> bool:
        return key.startswith(_ADMIN_PREFIX)

    @staticmethod
    def _check_now(now: float) -> None:
        if not math.isfinite(now):
            raise ValueError("now must be a finite timestamp")

    def _touch(self, key: str, now: float) -> deque:
        """Validate time ordering, record the call time, prune expired entries.

        Returns the user's live history deque (allowed timestamps within the window).
        """
        last = self._last_now.get(key)
        if last is not None and now < last:
            raise ValueError(
                f"now ({now}) is earlier than the last call for this user ({last})"
            )
        self._last_now[key] = now

        hist = self._history.get(key)
        if hist is None:
            hist = deque()
            self._history[key] = hist

        # An entry exactly `window` seconds old is expired.
        while hist and now - hist[0] >= self._window:
            hist.popleft()
        return hist

    def allow(self, user: str, now: float) -> bool:
        key = self._key(user)
        self._check_now(now)
        if self._is_admin(key):
            return True

        hist = self._touch(key, now)
        if len(hist) < self._limit:
            hist.append(now)
            return True
        return False

    def remaining(self, user: str, now: float) -> int:
        key = self._key(user)
        self._check_now(now)
        if self._is_admin(key):
            return -1

        hist = self._touch(key, now)
        return max(0, self._limit - len(hist))

    def reset(self, user: str) -> None:
        key = self._key(user)
        self._history.pop(key, None)
        self._last_now.pop(key, None)
