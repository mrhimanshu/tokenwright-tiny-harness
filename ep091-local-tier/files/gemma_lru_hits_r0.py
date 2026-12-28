from collections import OrderedDict

def lru_hits(capacity: int, ops: list) -> list:
    """
    Simulates an LRU cache of a given capacity based on a list of operations.

    Args:
        capacity: The maximum number of keys the cache can hold.
        ops: A list of tuples representing operations. ("get", key) or ("put", key, value).

    Returns:
        A list of results from all "get" operations.
    """
    if capacity < 0:
        capacity = 0

    cache = OrderedDict()
    results = []

    for op in ops:
        op_type = op[0]

        if op_type == 'put':
            key = op[1]
            value = op[2]

            if capacity == 0:
                continue

            # Case 1: Key exists (Update value and move to MRU)
            if key in cache:
                cache.move_to_end(key)
                cache[key] = value
            
            # Case 2: Key is new (Check capacity, evict if necessary, then add)
            else:
                if len(cache) >= capacity:
                    # Evict LRU (the first item in OrderedDict)
                    cache.popitem(last=False)
                
                # Add new item (it automatically goes to the end, MRU)
                cache[key] = value

        elif op_type == 'get':
            key = op[1]

            if key in cache:
                value = cache[key]
                # Mark as MRU
                cache.move_to_end(key)
                results.append(value)
            else:
                results.append(-1)

    return results
