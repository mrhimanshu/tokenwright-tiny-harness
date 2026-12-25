"""Per-user sliding window rate limiter.

State is held in memory and is lost on restart. The class is not thread-safe,
so multithreaded callers must synchronize access themselves.

Ids starting with "admin:" (in any capitalization) are never limited. The
limiter trusts the id it is given, so callers must stop ordinary users from
choosing that prefix.
"""

from collections import deque
from dataclasses import dataclass, field

_ADMIN_PREFIX = "admin:"


@dataclass
class _UserState:
    """History of one regular (non-admin) user."""

    last_now: float
    times: deque[float] = field(default_factory=deque)


class RateLimiter:
    """Allow each user at most `limit` requests per sliding `window` seconds."""

    def __init__(self, limit: int, window: float):
        """Create a limiter.

        Raises ValueError if `limit` is negative or `window` is not positive.
        A limit of 0 blocks every non-admin user.
        """
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = window
        self._users: dict[str, _UserState] = {}

    def allow(self, user: str, now: float) -> bool:
        """Return True and record the request if the user is under the limit.

        Denied requests are not counted. Raises ValueError if `now` is earlier
        than the last call for this user.
        """
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return True
        state = self._advance(key, now)
        if len(state.times) >= self._limit:
            return False
        state.times.append(now)
        return True

    def remaining(self, user: str, now: float) -> int:
        """Return how many more requests would be allowed at `now`.

        Returns -1 (unlimited) for admins. Uses none of the budget. Raises
        ValueError if `now` is earlier than the last call for this user.
        """
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return -1
        state = self._advance(key, now)
        return self._limit - len(state.times)

    def reset(self, user: str) -> None:
        """Erase one user's request history and last-call time."""
        self._users.pop(user.casefold(), None)

    def _advance(self, key: str, now: float) -> _UserState:
        """Move a user's state forward to `now` and drop expired requests."""
        state = self._users.get(key)
        if state is None:
            state = self._users[key] = _UserState(last_now=now)
        elif now < state.last_now:
            # Raise before changing anything.
            raise ValueError("now must not go backwards for a user")
        state.last_now = now
        # A request exactly `window` seconds old has already expired.
        while state.times and now - state.times[0] >= self._window:
            state.times.popleft()
        return state
