def version_compare(a: str, b: str) -> int:
    """Compare two dot-separated version strings of non-negative integers.

    Parts are compared numerically, left to right. A missing part is treated
    as 0, so "1.2" == "1.2.0".

    Returns -1 if a < b, 0 if a == b, and 1 if a > b.
    """
    pa = [int(p) for p in a.strip().split(".")] if a.strip() else [0]
    pb = [int(p) for p in b.strip().split(".")] if b.strip() else [0]

    length = max(len(pa), len(pb))
    pa.extend([0] * (length - len(pa)))
    pb.extend([0] * (length - len(pb)))

    for x, y in zip(pa, pb):
        if x < y:
            return -1
        if x > y:
            return 1
    return 0
