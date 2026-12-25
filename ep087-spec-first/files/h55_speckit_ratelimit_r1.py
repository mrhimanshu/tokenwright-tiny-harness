"""Sliding-window, per-user rate limiter.

Standard library only (Python 3.11). The caller supplies ``now`` on every
call, so the limiter never reads the system clock.

Rules:
- A request at time ``t`` counts against requests in the window
  ``(now - window, now]``. A request exactly ``window`` seconds old has expired.
- Only allowed requests are recorded. Denied requests do not consume budget.
- User IDs are case-folded, so ``"Bob"`` and ``"bob"`` are the same user.
- IDs whose normalized form starts with ``"admin:"`` are never limited and
  never tracked.
- For non-admin users, every call to ``allow`` or ``remaining`` records the
  last-seen time. A ``now`` earlier than that time raises ``ValueError``.
"""

import math
from collections import deque

ADMIN_PREFIX = "admin:"


class _UserState:
    """Per-user state: timestamps of allowed requests and the last call time."""

    __slots__ = ("allowed", "last_seen")

    def __init__(self) -> None:
        self.allowed = deque()
        self.last_seen = None


class RateLimiter:
    """Sliding-window rate limiter keyed by case-folded user ID.

    Args:
        limit: Maximum number of allowed requests per user in any window.
            Must be >= 0. ``limit=0`` blocks every non-admin user.
        window: Window length in seconds. Must be finite and > 0.

    Raises:
        ValueError: If ``limit`` is negative, or ``window`` is not a
            positive finite number.
    """

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must be >= 0")
        window = float(window)
        if not math.isfinite(window) or window <= 0:
            raise ValueError("window must be a positive finite number")
        self._limit = limit
        self._window = window
        self._users = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def allow(self, user: str, now: float) -> bool:
        """Return True if the request is permitted, False if denied.

        Allowed requests are recorded against the user's budget. Denied
        requests are not recorded.

        Raises:
            ValueError: If ``user`` is empty, ``now`` is NaN or infinite,
                or ``now`` is earlier than the user's last call.
        """
        key = self._normalize(user)
        self._check_now(now)
        if self._is_admin(key):
            return True

        state = self._prepare(key, now)
        if len(state.allowed) < self._limit:
            state.allowed.append(now)
            return True
        return False

    def remaining(self, user: str, now: float) -> int:
        """Return how many more requests would be allowed at time ``now``.

        Admin users get -1, meaning unlimited. This method does not record
        a request, but it does advance the user's last-seen time.

        Raises:
            ValueError: If ``user`` is empty, ``now`` is NaN or infinite,
                or ``now`` is earlier than the user's last call.
        """
        key = self._normalize(user)
        self._check_now(now)
        if self._is_admin(key):
            return -1

        state = self._prepare(key, now)
        return max(0, self._limit - len(state.allowed))

    def reset(self, user: str) -> None:
        """Clear all history and last-seen time for one user.

        Resetting an unknown user is a no-op.

        Raises:
            ValueError: If ``user`` is empty.
        """
        key = self._normalize(user)
        self._users.pop(key, None)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize(user: str) -> str:
        """Validate and case-fold a user ID. Whitespace is not trimmed."""
        if not isinstance(user, str):
            raise TypeError("user id must be a string")
        if user == "":
            raise ValueError("user id must not be empty")
        return user.casefold()

    @staticmethod
    def _check_now(now: float) -> None:
        """Reject timestamps that cannot be ordered against a window."""
        if not math.isfinite(now):
            raise ValueError("now must be a finite number")

    @staticmethod
    def _is_admin(key: str) -> bool:
        """Admin IDs are exempt from limiting and tracking."""
        return key.startswith(ADMIN_PREFIX)

    def _prepare(self, key: str, now: float) -> _UserState:
        """Enforce time ordering, create state if needed, prune, and
        record the call time.

        All validation happens before any state is created or changed, so
        a failing call leaves the limiter untouched.
        """
        state = self._users.get(key)
        if state is not None and now < state.last_seen:
            raise ValueError("now must not be earlier than the last call for this user")
        if state is None:
            state = _UserState()
            self._users[key] = state
        self._prune(state, now)
        state.last_seen = now
        return state

    def _prune(self, state: _UserState, now: float) -> None:
        """Drop allowed timestamps that are at least ``window`` seconds old.

        Timestamps are stored in nondecreasing order, so expired entries
        are always at the left end of the deque.
        """
        allowed = state.allowed
        window = self._window
        while allowed and now - allowed[0] >= window:
            allowed.popleft()
