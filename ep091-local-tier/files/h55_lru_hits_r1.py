from collections import OrderedDict


def lru_hits(capacity: int, ops: list) -> list:
    """Simulate an LRU cache and return the results of all 'get' operations.

    - "get": returns the stored value (or -1 if absent). If present, the key
      becomes the most recently used.
    - "put": inserts or updates the key, marking it most recently used. If the
      cache then holds more than `capacity` keys, the least recently used key
      is evicted. With capacity 0, nothing is ever stored.
    """
    results = []
    cache = OrderedDict()  # ordering: least recently used first

    for op in ops:
        if not op:
            continue
        kind = op[0]

        if kind == "get":
            key = op[1]
            if key in cache:
                cache.move_to_end(key)
                results.append(cache[key])
            else:
                results.append(-1)

        elif kind == "put":
            key, value = op[1], op[2]
            if capacity <= 0:
                continue
            if key in cache:
                cache[key] = value
                cache.move_to_end(key)
            else:
                cache[key] = value
                if len(cache) > capacity:
                    cache.popitem(last=False)

    return results
