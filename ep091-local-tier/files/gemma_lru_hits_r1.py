from collections import OrderedDict

def lru_hits(capacity: int, ops: list) -> list:
    """
    Simulates an LRU cache with a given capacity.

    Args:
        capacity: Maximum number of items the cache can hold.
        ops: List of operations. ('get', key) or ('put', key, value).

    Returns:
        The list of results of the 'get' operations in order.
    """
    # OrderedDict maintains insertion order. We treat the front of the
    # OrderedDict as the Least Recently Used (LRU) and the back as the Most Recently Used (MRU).
    cache = OrderedDict()
    results = []

    for op in ops:
        op_type = op[0]

        if op_type == 'get':
            key = op[1]
            if key in cache:
                # Cache hit: Retrieve value and mark as MRU by moving it to the end
                value = cache[key]
                cache.move_to_end(key)
                results.append(value)
            else:
                # Cache miss
                results.append(-1)
        
        elif op_type == 'put':
            key = op[1]
            value = op[2]

            # Update or Insert
            if key in cache:
                # Key exists: Update value and mark as MRU
                cache[key] = value
                cache.move_to_end(key)
            else:
                # New key: Insert at the MRU end
                cache[key] = value
                
                # Check capacity and evict LRU if necessary
                if len(cache) > capacity:
                    # Remove the item at the front (LRU)
                    # popitem(last=False) removes the item inserted first
                    cache.popitem(last=False)
                    
    return results
