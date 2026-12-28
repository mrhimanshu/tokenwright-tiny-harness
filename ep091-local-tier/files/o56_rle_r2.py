from itertools import groupby


def rle_encode(s: str) -> str:
    """Run-length encode s: each maximal run becomes the character plus its length."""
    return "".join(f"{ch}{sum(1 for _ in group)}" for ch, group in groupby(s))
