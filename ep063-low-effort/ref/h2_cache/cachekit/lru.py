import time


class TTLCache:
    def __init__(self, capacity, ttl, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock
        self._data = {}
        self.hits = 0
        self.misses = 0

    def _expired(self, expires_at):
        return self.clock() >= expires_at

    def get(self, key, default=None):
        item = self._data.get(key)
        if item is None:
            self.misses += 1
            return default
        value, exp = item
        if self._expired(exp):
            del self._data[key]
            self.misses += 1
            return default
        self._data[key] = self._data.pop(key)
        self.hits += 1
        return value

    def put(self, key, value, ttl=None):
        exp = self.clock() + (self.ttl if ttl is None else ttl)
        self._data.pop(key, None)
        self._data[key] = (value, exp)
        if len(self._data) > self.capacity:
            for k in [k for k, (_, e) in self._data.items() if self._expired(e)]:
                del self._data[k]
        while len(self._data) > self.capacity:
            del self._data[next(iter(self._data))]

    def __len__(self):
        return sum(1 for _, e in self._data.values() if not self._expired(e))

    def hit_rate(self):
        total = self.hits + self.misses
        return self.hits / total if total else 0.0
