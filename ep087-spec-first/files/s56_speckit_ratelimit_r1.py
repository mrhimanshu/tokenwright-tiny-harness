"""Per-user sliding-window rate limiter.

State is held in memory and the class is not thread-safe. Callers that share
a limiter between threads must serialise access to it.
"""

from collections import deque
from dataclasses import dataclass, field

_ADMIN_PREFIX = "admin:"


@dataclass
class _UserState:
    """Tracked state for one non-admin user."""

    hits: deque[float] = field(default_factory=deque)
    last_seen: float = float("-inf")


class RateLimiter:
    """Allow each user at most `limit` requests per sliding `window` seconds.

    User IDs are case-insensitive. IDs starting with "admin:" are never
    limited or tracked.
    """

    def __init__(self, limit: int, window: float):
        """Create a limiter.

        Raises ValueError if `limit` is negative or `window` is not positive.
        """
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = window
        self._users: dict[str, _UserState] = {}

    def allow(self, user: str, now: float) -> bool:
        """Return whether the request may proceed, recording it if so.

        Denied requests do not use any budget. Raises ValueError if `now` is
        earlier than the last call for this non-admin user.
        """
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return True

        state = self._advance(key, now)
        if len(state.hits) >= self._limit:
            return False
        state.hits.append(now)
        return True

    def remaining(self, user: str, now: float) -> int:
        """Return how many more requests would be allowed at `now`.

        Returns -1 for admins. Does not use any budget. Raises ValueError if
        `now` is earlier than the last call for this non-admin user.
        """
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return -1

        state = self._advance(key, now)
        return self._limit - len(state.hits)

    def reset(self, user: str) -> None:
        """Erase one user's request history and last-call time."""
        self._users.pop(user.casefold(), None)

    def _advance(self, key: str, now: float) -> _UserState:
        """Move a user's state forward to `now` and drop expired requests."""
        state = self._users.get(key)
        if state is None:
            state = self._users[key] = _UserState()

        if now < state.last_seen:
            raise ValueError("now must not go backwards for a user")
        state.last_seen = now

        while state.hits and now - state.hits[0] >= self._window:
            state.hits.popleft()
        return state
