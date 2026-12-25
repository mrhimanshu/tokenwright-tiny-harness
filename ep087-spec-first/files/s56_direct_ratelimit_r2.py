"""Sliding-window rate limiter (standard library only)."""

from collections import deque
from dataclasses import dataclass, field
from threading import Lock

_ADMIN_PREFIX = "admin:"


@dataclass
class _UserState:
    last_seen: float
    hits: deque[float] = field(default_factory=deque)  # allowed requests only


class RateLimiter:
    """Allow at most `limit` requests per user in any `window` seconds.

    User ids are case-insensitive. Ids starting with "admin:" (in any case)
    are never limited or tracked. Safe to share between threads.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = window
        self._users: dict[str, _UserState] = {}
        self._lock = Lock()

    def allow(self, user: str, now: float) -> bool:
        """Return True and record the request if the user is within budget."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return True
        with self._lock:
            state = self._advance(key, now)
            if len(state.hits) >= self._limit:
                return False
            state.hits.append(now)
            return True

    def remaining(self, user: str, now: float) -> int:
        """Return how many requests would be allowed now (-1 means unlimited)."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return -1
        with self._lock:
            return self._limit - len(self._advance(key, now).hits)

    def reset(self, user: str) -> None:
        """Forget everything about one user, including their last call time."""
        with self._lock:
            self._users.pop(user.casefold(), None)

    def _advance(self, key: str, now: float) -> _UserState:
        """Move a user's clock to `now` and drop expired hits. Lock must be held."""
        state = self._users.get(key)
        if state is None:
            state = self._users[key] = _UserState(last_seen=now)
        elif now < state.last_seen:
            raise ValueError("time went backwards for this user")
        state.last_seen = now
        while state.hits and now - state.hits[0] >= self._window:
            state.hits.popleft()
        return state
