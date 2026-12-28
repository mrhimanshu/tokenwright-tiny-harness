def chunk(items: list, n: int) -> list:
    """Split items into consecutive chunks of length n (last may be shorter).

    Returns a list of lists; [] for an empty input.
    """
    return [list(items[i:i + n]) for i in range(0, len(items), n)]
