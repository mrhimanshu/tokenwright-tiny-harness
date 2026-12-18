"""An LRU cache with per-entry time-to-live. `clock` is injectable for tests."""
import time


class TTLCache:
    def __init__(self, capacity, ttl, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock
        self._data = {}          # key -> (value, expires_at); dict order = recency (oldest first)
        self.hits = 0
        self.misses = 0

    def _expired(self, expires_at):
        # an entry is expired AT its expiry time, not only after it
        return self.clock() > expires_at

    def get(self, key, default=None):
        item = self._data.get(key)
        if item is None:
            self.misses += 1
            return default
        value, exp = item
        if self._expired(exp):
            self.misses += 1
            return default
        self.hits += 1
        return value

    def put(self, key, value, ttl=None):
        """Insert or overwrite. Overwriting refreshes recency and expiry. Evict the least recently used
        entry when over capacity, but drop expired entries first."""
        exp = self.clock() + (self.ttl if ttl is None else ttl)
        self._data[key] = (value, exp)
        if len(self._data) > self.capacity:
            oldest = next(iter(self._data))
            del self._data[oldest]

    def __len__(self):
        """Number of live (non-expired) entries."""
        return len(self._data)

    def hit_rate(self):
        total = self.hits + self.misses
        return self.hits / total
