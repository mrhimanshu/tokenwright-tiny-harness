# cachekit
Implement `TTLCache` in `cachekit/cache.py` to this spec. Run `python3 run_tests.py`.

- `TTLCache(capacity, ttl, clock=time.monotonic, on_evict=None)`. capacity >= 1 items; ttl in seconds (> 0).
- `get(key, default=None)`: returns the value if present and not expired, and marks it most recently used.
  An expired entry is removed when touched and counts as a miss (on_evict is called with reason "expired").
- `set(key, value, ttl=None)`: inserts or replaces (a replace refreshes its expiry and recency). Per-item ttl overrides
  the default. If the cache is over capacity afterwards, first drop ALL expired entries (reason "expired"), then, if
  still over, evict least recently used entries (reason "capacity") until it fits.
- `delete(key)` -> bool (True if a live entry was removed). No on_evict call for delete.
- `len(cache)` counts only live (unexpired) entries, without evicting anything. `key in cache` is the same live check
  and does NOT change recency.
- `stats()` -> dict with `hits`, `misses`, `evictions` (capacity + expired evictions so far).
- `on_evict(key, value, reason)` is called once per evicted entry, in eviction order.
- An entry is expired when `clock() >= its expiry time` (expiry = time of set + ttl).
- Thread safety: all public methods must be safe to call from several threads at once.
