from collections import deque


class RateLimiter:
    """Per-user sliding-window rate limiter.

    A request at time t counts against requests made in the last `window`
    seconds. A request exactly `window` seconds old has expired.

    - Denied requests are not recorded; only allowed requests count.
    - User ids are case-insensitive.
    - Ids starting with "admin:" are never limited and never tracked.
    - Passing a `now` earlier than the previous call for the same user
      raises ValueError.
    """

    _ADMIN_PREFIX = "admin:"

    def __init__(self, limit: int, window: float):
        if limit < 0:
            raise ValueError("limit must be non-negative")
        if not (window > 0):
            raise ValueError("window must be positive")
        self.limit = limit
        self.window = window
        self._history: dict[str, deque] = {}
        self._last_now: dict[str, float] = {}

    @staticmethod
    def _key(user: str) -> str:
        return user.lower()

    def _is_admin(self, key: str) -> bool:
        return key.startswith(self._ADMIN_PREFIX)

    def _check_and_record_time(self, key: str, now: float) -> None:
        last = self._last_now.get(key)
        if last is not None and now < last:
            raise ValueError(
                f"time went backwards for user {key!r}: {now} < {last}"
            )
        self._last_now[key] = now

    def _prune(self, timestamps: deque, now: float) -> None:
        # Drop requests that are at least `window` seconds old.
        while timestamps and now - timestamps[0] >= self.window:
            timestamps.popleft()

    def allow(self, user: str, now: float) -> bool:
        key = self._key(user)
        if self._is_admin(key):
            return True

        self._check_and_record_time(key, now)
        timestamps = self._history.setdefault(key, deque())
        self._prune(timestamps, now)

        if len(timestamps) < self.limit:
            timestamps.append(now)
            return True
        return False

    def remaining(self, user: str, now: float) -> int:
        key = self._key(user)
        if self._is_admin(key):
            return -1

        self._check_and_record_time(key, now)
        timestamps = self._history.get(key)
        if timestamps is None:
            return self.limit
        self._prune(timestamps, now)
        return max(0, self.limit - len(timestamps))

    def reset(self, user: str) -> None:
        key = self._key(user)
        self._history.pop(key, None)
        self._last_now.pop(key, None)
