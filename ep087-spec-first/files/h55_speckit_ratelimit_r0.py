"""
Per-user sliding-window rate limiter.

Single-process, in-memory, and not thread-safe. Callers that share an
instance across threads must add their own synchronization.

Behavior summary:
- Each non-admin user may have at most `limit` allowed requests whose
  timestamps satisfy `now - t < window`.
- Denied requests are never recorded.
- User ids are normalized with str.casefold(), so ids that differ only in
  case share one budget.
- Ids whose normalized form starts with "admin:" are never limited and are
  never stored.
- All time comes from the caller-supplied `now`. The module never reads the
  wall clock, so results are deterministic for a given call sequence.
- For each non-admin user, the most recent `now` seen by allow() or
  remaining() (allowed or denied) is tracked, and a call with an earlier
  `now` raises ValueError without changing state.

Memory note: a user's record persists after its timestamps expire, because
the last-seen time is needed to enforce time ordering. Records are removed
only by reset(). Memory therefore grows with the number of distinct
non-admin ids seen since construction or the last reset for that id.
"""

from __future__ import annotations

import math
from collections import deque

__all__ = ["RateLimiter"]

_ADMIN_PREFIX = "admin:"
_ADMIN_REMAINING = -1


class _UserState:
    """Per-user history: timestamps of allowed requests still in the window,
    plus the most recent `now` seen for this user."""

    __slots__ = ("timestamps", "last_seen")

    def __init__(self, last_seen: float) -> None:
        self.timestamps: deque[float] = deque()
        self.last_seen: float = last_seen


def _normalize(user: str) -> str:
    """Return the canonical key for a user id (case-insensitive)."""
    return user.casefold()


def _is_admin(key: str) -> bool:
    """Return True if a normalized key belongs to an admin account."""
    return key.startswith(_ADMIN_PREFIX)


def _check_time(now: float) -> None:
    """Reject NaN and infinite timestamps, which make ordering meaningless."""
    if not math.isfinite(now):
        raise ValueError(f"now must be a finite number, got {now!r}")


class RateLimiter:
    """Sliding-window rate limiter keyed by user id.

    Args:
        limit: Maximum number of allowed requests per user inside any
            window of length `window`. Must be >= 0. A limit of 0 blocks
            all non-admin users.
        window: Window length in seconds. Must be finite and > 0.

    Raises:
        ValueError: If `limit` is negative, or `window` is not finite or
            is not greater than zero.
    """

    def __init__(self, limit: int, window: float) -> None:
        if limit < 0:
            raise ValueError(f"limit must be >= 0, got {limit!r}")
        if not math.isfinite(window):
            raise ValueError(f"window must be finite, got {window!r}")
        if window <= 0:
            raise ValueError(f"window must be > 0, got {window!r}")

        self._limit: int = int(limit)
        self._window: float = float(window)
        self._users: dict[str, _UserState] = {}

    def _state_for(self, key: str, now: float) -> _UserState:
        """Return the state for a non-admin key, ready for a call at `now`.

        Enforces time ordering, creates the state if absent, prunes expired
        timestamps, and advances last_seen. Called only after `now` has been
        validated. A ValueError raised here leaves all state unchanged,
        because the check happens before any mutation.
        """
        state = self._users.get(key)
        if state is None:
            state = _UserState(last_seen=now)
            self._users[key] = state
        else:
            if now < state.last_seen:
                raise ValueError(
                    f"time went backwards for user {key!r}: "
                    f"now={now!r} < last seen {state.last_seen!r}"
                )
            self._prune(state, now)
            state.last_seen = now
        return state

    def _prune(self, state: _UserState, now: float) -> None:
        """Drop timestamps that have expired at `now`.

        Expiry rule: a request at time t is expired when now - t >= window.
        The deque is sorted because `now` never decreases for a user, so
        expired entries are always at the left.
        """
        timestamps = state.timestamps
        window = self._window
        while timestamps and now - timestamps[0] >= window:
            timestamps.popleft()

    def allow(self, user: str, now: float) -> bool:
        """Return True if `user` may proceed at time `now`, recording the
        request only when it is allowed.

        Admin ids ("admin:" prefix, case-insensitive) always return True and
        are not recorded.

        Raises:
            ValueError: If `now` is NaN or infinite, or if `now` is earlier
                than the last `now` seen for this non-admin user.
        """
        _check_time(now)
        key = _normalize(user)
        if _is_admin(key):
            return True

        state = self._state_for(key, now)
        if len(state.timestamps) < self._limit:
            state.timestamps.append(now)
            return True
        return False

    def remaining(self, user: str, now: float) -> int:
        """Return how many more requests `user` could make at time `now`.

        Admin ids return -1, which means unlimited. This call never records
        a request and never changes the user's budget. It does count as a
        call for time-ordering purposes.

        Raises:
            ValueError: If `now` is NaN or infinite, or if `now` is earlier
                than the last `now` seen for this non-admin user.
        """
        _check_time(now)
        key = _normalize(user)
        if _is_admin(key):
            return _ADMIN_REMAINING

        state = self._state_for(key, now)
        return max(0, self._limit - len(state.timestamps))

    def reset(self, user: str) -> None:
        """Erase all history for `user`, including its last-seen time.

        Unknown users are a no-op. Other users are not affected. After a
        reset, any finite `now` is accepted for this user.
        """
        self._users.pop(_normalize(user), None)
