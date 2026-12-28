def caesar(s: str, k: int) -> str:
    """Shift each ASCII letter in s by k places, wrapping and preserving case.

    k may be negative or larger than 26. All other characters are unchanged.
    """
    shift = k % 26  # Python's % yields a non-negative result for positive modulus
    out = []
    for ch in s:
        if 'a' <= ch <= 'z':
            out.append(chr((ord(ch) - ord('a') + shift) % 26 + ord('a')))
        elif 'A' <= ch <= 'Z':
            out.append(chr((ord(ch) - ord('A') + shift) % 26 + ord('A')))
        else:
            out.append(ch)
    return ''.join(out)
