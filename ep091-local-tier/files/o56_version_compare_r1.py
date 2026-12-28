from itertools import zip_longest


def version_compare(a: str, b: str) -> int:
    """Compare two dotted version strings numerically.

    Returns -1 if a < b, 0 if equal, 1 if a > b. Missing parts count as 0.
    """
    parts_a = [int(p) for p in a.split(".")]
    parts_b = [int(p) for p in b.split(".")]

    for x, y in zip_longest(parts_a, parts_b, fillvalue=0):
        if x != y:
            return -1 if x < y else 1
    return 0
