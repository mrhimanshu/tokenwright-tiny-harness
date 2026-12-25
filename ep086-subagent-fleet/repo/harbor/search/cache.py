_CACHE = {}


def fetch(key):
    """Local in-memory cache lookup (no network)."""
    return _CACHE.get(key)


def warm(keys):
    return [fetch(k) for k in keys]
