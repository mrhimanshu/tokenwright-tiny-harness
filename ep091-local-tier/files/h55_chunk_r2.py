def chunk(items: list, n: int) -> list:
    """Split items into consecutive chunks of length n (last chunk may be shorter)."""
    return [list(items[i:i + n]) for i in range(0, len(items), n)]
