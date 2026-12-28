def version_compare(a: str, b: str) -> int:
    """Compare two dot-separated version strings of non-negative integers.

    Parts are compared numerically, left to right. A missing part counts as 0,
    so "1.2" == "1.2.0". Returns -1 if a < b, 0 if equal, 1 if a > b.
    """
    pa = [int(p) for p in a.strip().split(".")] if a.strip() else [0]
    pb = [int(p) for p in b.strip().split(".")] if b.strip() else [0]

    length = max(len(pa), len(pb))
    pa += [0] * (length - len(pa))
    pb += [0] * (length - len(pb))

    if pa < pb:
        return -1
    if pa > pb:
        return 1
    return 0
