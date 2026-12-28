def caesar(s: str, k: int) -> str:
    """Shift ASCII letters in s by k places, wrapping around and keeping case."""
    k %= 26
    result = []
    for ch in s:
        if 'a' <= ch <= 'z':
            result.append(chr((ord(ch) - 97 + k) % 26 + 97))
        elif 'A' <= ch <= 'Z':
            result.append(chr((ord(ch) - 65 + k) % 26 + 65))
        else:
            result.append(ch)
    return ''.join(result)
