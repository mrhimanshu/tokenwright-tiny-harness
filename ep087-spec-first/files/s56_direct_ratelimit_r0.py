"""A small sliding-window rate limiter."""

from collections import deque
from decimal import Decimal
from threading import Lock

_ADMIN_PREFIX = "admin:"


def _exact(seconds: float) -> Decimal:
    """Convert to Decimal as written, so that 0.3 - 0.1 is exactly 0.2."""
    return Decimal(str(float(seconds)))


class _UserState:
    def __init__(self) -> None:
        self.last_seen: Decimal | None = None
        self.allowed: deque[Decimal] = deque()  # timestamps, oldest first


class RateLimiter:
    """Allow each user at most `limit` requests in any `window` seconds.

    User ids are case-insensitive. Ids starting with "admin:" (in any case)
    are never limited or tracked. Only allowed requests use up the budget.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = _exact(window)
        self._users: dict[str, _UserState] = {}
        self._lock = Lock()

    def allow(self, user: str, now: float) -> bool:
        """Return True and record the request if the user has budget left."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return True
        with self._lock:
            time = _exact(now)
            state = self._advance(key, time)
            if len(state.allowed) >= self._limit:
                return False
            state.allowed.append(time)
            return True

    def remaining(self, user: str, now: float) -> int:
        """Return how many requests are allowed right now (-1 if unlimited)."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return -1
        with self._lock:
            state = self._advance(key, _exact(now))
            return self._limit - len(state.allowed)

    def reset(self, user: str) -> None:
        """Forget everything about a user, including their last timestamp."""
        with self._lock:
            self._users.pop(user.casefold(), None)

    def _advance(self, key: str, now: Decimal) -> _UserState:
        """Move a user's clock to `now` and drop expired requests."""
        state = self._users.setdefault(key, _UserState())
        if state.last_seen is not None and now < state.last_seen:
            raise ValueError("time went backwards for this user")
        state.last_seen = now
        while state.allowed and now - state.allowed[0] >= self._window:
            state.allowed.popleft()
        return state
