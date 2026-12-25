"""In-memory, per-user sliding-window rate limiter.

Rules:
- A non-admin request at time ``now`` is allowed if fewer than ``limit``
  previously allowed requests for that user have timestamps ``s`` with
  ``now - s < window``. An entry exactly ``window`` seconds old has expired.
- Denied requests are never recorded in the budget.
- User ids are normalized with ``str.lower()``. Normalized ids beginning with
  ``"admin:"`` are never limited and are never recorded.
- For each non-admin user, ``now`` must not be earlier than the ``now`` of the
  previous ``allow`` or ``remaining`` call for that user (allowed or denied).
  Otherwise ``ValueError`` is raised and no state changes.
- ``now`` must be finite for every call, including admin calls.

This module is not thread-safe. Callers must serialize access.
"""

import math
from collections import deque

__all__ = ["RateLimiter"]

_ADMIN_PREFIX = "admin:"


def _normalize(user: str) -> str:
    return user.lower()


def _is_admin(key: str) -> bool:
    return key.startswith(_ADMIN_PREFIX)


class _UserState:
    """Per-user record: allowed timestamps inside the window and last-seen time."""

    __slots__ = ("allowed", "last_seen")

    def __init__(self, last_seen: float) -> None:
        self.allowed: deque = deque()
        self.last_seen: float = last_seen


class RateLimiter:
    """Per-user sliding-window rate limiter with caller-supplied time.

    Args:
        limit: Maximum allowed requests per user within any trailing window.
            Must be >= 0. A limit of 0 denies every non-admin request.
        window: Window length in seconds. Must be finite and > 0.

    Raises:
        ValueError: If ``limit`` is negative, or ``window`` is not finite or
            not strictly positive.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must be >= 0")
        if not math.isfinite(window):
            raise ValueError("window must be finite")
        if window <= 0:
            raise ValueError("window must be > 0")
        self.limit = limit
        self.window = window
        self._users: dict = {}

    def allow(self, user: str, now: float) -> bool:
        """Return True if the request is permitted, and record it if so.

        Admin ids always return True and are not recorded. Denied requests
        are not recorded toward the budget, but they do update the user's
        last-seen time.

        Raises:
            ValueError: If ``now`` is not finite, or if ``now`` is earlier
                than the previous call for this non-admin user.
        """
        self._check_now(now)
        key = _normalize(user)
        if _is_admin(key):
            return True
        state = self._begin(key, now)
        if len(state.allowed) < self.limit:
            state.allowed.append(now)
            return True
        return False

    def remaining(self, user: str, now: float) -> int:
        """Return how many more requests would be allowed at ``now``.

        Returns -1 for admin ids (unlimited). Does not record a request or
        change the budget. Updates the user's last-seen time.

        Raises:
            ValueError: If ``now`` is not finite, or if ``now`` is earlier
                than the previous call for this non-admin user.
        """
        self._check_now(now)
        key = _normalize(user)
        if _is_admin(key):
            return -1
        state = self._begin(key, now)
        return max(0, self.limit - len(state.allowed))

    def reset(self, user: str) -> None:
        """Clear all history and the last-seen time for one user.

        Does nothing if the user has no record. Resetting an admin id is a
        no-op because admins are never recorded.
        """
        self._users.pop(_normalize(user), None)

    @staticmethod
    def _check_now(now: float) -> None:
        if not math.isfinite(now):
            raise ValueError("now must be finite")

    def _begin(self, key: str, now: float) -> _UserState:
        """Validate ordering, then prune and update last-seen for a non-admin user.

        The ordering check runs before any mutation, so a rejected call leaves
        no trace.
        """
        state = self._users.get(key)
        if state is not None and now < state.last_seen:
            raise ValueError("now must not be earlier than the previous call for this user")
        if state is None:
            state = _UserState(last_seen=now)
            self._users[key] = state
        else:
            state.last_seen = now
        allowed = state.allowed
        while allowed and now - allowed[0] >= self.window:
            allowed.popleft()
        return state
