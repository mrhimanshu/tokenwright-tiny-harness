def caesar(s: str, k: int) -> str:
    """Shift each ASCII letter in s by k positions, wrapping and preserving case.

    Non-letter characters are returned unchanged. k may be negative or exceed 26.
    """
    shift = k % 26  # Python's % yields a non-negative result for negative k
    out = []
    for ch in s:
        if 'a' <= ch <= 'z':
            out.append(chr((ord(ch) - ord('a') + shift) % 26 + ord('a')))
        elif 'A' <= ch <= 'Z':
            out.append(chr((ord(ch) - ord('A') + shift) % 26 + ord('A')))
        else:
            out.append(ch)
    return ''.join(out)
