from collections import OrderedDict


def lru_hits(capacity: int, ops: list) -> list:
    """Simulate an LRU cache and return the results of all "get" operations."""
    cache = OrderedDict()
    results = []
    for op in ops:
        if op[0] == "get":
            key = op[1]
            if key in cache:
                cache.move_to_end(key)
                results.append(cache[key])
            else:
                results.append(-1)
        elif op[0] == "put":
            _, key, value = op
            if capacity <= 0:
                continue
            cache[key] = value
            cache.move_to_end(key)
            if len(cache) > capacity:
                cache.popitem(last=False)
        else:
            raise ValueError(f"unknown operation: {op[0]!r}")
    return results
