def chunk(items: list, n: int) -> list:
    """Split items into consecutive chunks of length n (last may be shorter)."""
    if n < 1:
        raise ValueError("n must be >= 1")
    return [list(items[i:i + n]) for i in range(0, len(items), n)]
