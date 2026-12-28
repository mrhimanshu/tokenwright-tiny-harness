def rle_encode(s: str) -> str:
    """Run-length encode s: each maximal run of the same character becomes
    the character followed by the run length in decimal. Returns "" for ""."""
    if not s:
        return ""
    parts = []
    current = s[0]
    count = 1
    for ch in s[1:]:
        if ch == current:
            count += 1
        else:
            parts.append(f"{current}{count}")
            current = ch
            count = 1
    parts.append(f"{current}{count}")
    return "".join(parts)
