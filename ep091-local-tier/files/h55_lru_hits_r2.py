from collections import OrderedDict


def lru_hits(capacity: int, ops: list) -> list:
    """Simulate an LRU cache and return results of all 'get' operations in order.

    - "get" returns the stored value (or -1 if absent) and marks the key
      as most recently used when present.
    - "put" inserts or updates the key, marks it most recently used, and
      evicts the least recently used key if the cache exceeds capacity.
    - With capacity 0, nothing is ever stored.
    """
    results = []
    cache = OrderedDict()

    for op in ops:
        kind = op[0]
        if kind == "get":
            key = op[1]
            if key in cache:
                cache.move_to_end(key)
                results.append(cache[key])
            else:
                results.append(-1)
        elif kind == "put":
            if capacity <= 0:
                continue
            key, value = op[1], op[2]
            if key in cache:
                cache.move_to_end(key)
            cache[key] = value
            while len(cache) > capacity:
                cache.popitem(last=False)
        else:
            raise ValueError(f"unknown operation: {kind!r}")

    return results
