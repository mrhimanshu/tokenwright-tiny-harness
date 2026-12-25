"""Sliding-window rate limiter.

Each user may have at most ``limit`` allowed requests within the last
``window`` seconds. A request exactly ``window`` seconds old has expired.
Timestamps are supplied by the caller; no system clock is read.

User ids are case-insensitive. Ids starting with "admin:" are never limited
or tracked, so callers must not let untrusted clients choose their own id.

State is held in memory, inactive users are not evicted, and the class is
not thread-safe.
"""

from collections import deque
from dataclasses import dataclass, field

__all__ = ["RateLimiter"]

_ADMIN_PREFIX = "admin:"


@dataclass
class _ClientState:
    """History of one non-admin user."""

    last_seen: float
    hits: deque[float] = field(default_factory=deque)


class RateLimiter:
    """Per-user sliding-window rate limiter."""

    def __init__(self, limit: int, window: float):
        """Create a limiter.

        Raises ValueError if limit is negative or window is not positive.
        A limit of 0 blocks every non-admin user.
        """
        if limit < 0:
            raise ValueError("limit must not be negative")
        if not window > 0:  # also rejects NaN
            raise ValueError("window must be positive")
        self._limit = limit
        self._window = window
        self._clients: dict[str, _ClientState] = {}

    def allow(self, user: str, now: float) -> bool:
        """Return whether a request is allowed, recording it only if it is.

        Raises ValueError if time goes backwards for a non-admin user.
        """
        state = self._advance(user, now)
        if state is None:
            return True
        if len(state.hits) >= self._limit:
            return False
        state.hits.append(now)
        return True

    def remaining(self, user: str, now: float) -> int:
        """Return how many more requests are allowed now, or -1 for admins.

        Uses no budget, but does count as the latest call for time ordering.
        Raises ValueError if time goes backwards for a non-admin user.
        """
        state = self._advance(user, now)
        if state is None:
            return -1
        return self._limit - len(state.hits)

    def reset(self, user: str) -> None:
        """Erase one user's request history and latest timestamp."""
        self._clients.pop(user.casefold(), None)

    def _advance(self, user: str, now: float) -> _ClientState | None:
        """Move a user's state forward to now. Return None for admins."""
        key = user.casefold()
        if key.startswith(_ADMIN_PREFIX):
            return None

        state = self._clients.get(key)
        if state is None:
            state = self._clients[key] = _ClientState(last_seen=now)
        elif now < state.last_seen:
            # Raise before changing anything.
            raise ValueError("now must not go backwards for a user")

        state.last_seen = now
        while state.hits and now - state.hits[0] >= self._window:
            state.hits.popleft()
        return state
