from collections import OrderedDict

def lru_hits(capacity: int, ops: list) -> list:
    """
    Simulates an LRU cache and returns the results of 'get' operations.

    :param capacity: Maximum number of items the cache can hold.
    :param ops: A list of operation tuples:
                ("get", key) or ("put", key, value).
    :return: A list containing the results of the "get" operations.
    """
    # OrderedDict maintains insertion order, making LRU (Least Recently Used)
    # the start of the dictionary and MRU (Most Recently Used) the end.
    cache = OrderedDict()
    results = []

    for op in ops:
        op_type = op[0]

        if op_type == 'get':
            key = op[1]
            if key in cache:
                # Hit: retrieve value and mark as MRU
                value = cache[key]
                cache.move_to_end(key)
                results.append(value)
            else:
                # Miss
                results.append(-1)

        elif op_type == 'put':
            key, value = op[1], op[2]

            # Update or insert the key-value pair
            if key in cache:
                # Update value and mark as MRU
                cache[key] = value
                cache.move_to_end(key)
            else:
                # New insertion
                cache[key] = value
                
                # Eviction logic: If size exceeds capacity, remove LRU item
                if capacity > 0 and len(cache) > capacity:
                    # popitem(last=False) removes and returns the (key, value) of the LRU item
                    cache.popitem(last=False)
                elif capacity == 0:
                    # If capacity is 0, remove the item immediately after insertion
                    cache.popitem(last=False)

    return results
