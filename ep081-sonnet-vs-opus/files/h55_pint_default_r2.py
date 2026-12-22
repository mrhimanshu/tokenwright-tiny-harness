"""
parse_int(s, base=10): a re-implementation of Python 3.11's int(str, base)
parsing rules, without calling int(), float(), eval, exec, ast, decimal or
fractions. Only unicodedata is used, for Unicode decimal digit values.
"""

import unicodedata

# CPython 3.11 default sys.int_info / int_max_str_digits limit.
_MAX_STR_DIGITS = 4300


def _digit_value(ch):
    """Return the value of ch as a digit (0..35), or -1 if it is not a digit/letter.

    ASCII digits and ASCII letters (case-insensitive) map to 0..9 and 10..35.
    Any other Unicode character with the decimal property (Nd) maps to its
    decimal value. Everything else is -1.
    """
    o = ord(ch)
    if 48 <= o <= 57:          # '0'..'9'
        return o - 48
    if 97 <= o <= 122:         # 'a'..'z'
        return o - 97 + 10
    if 65 <= o <= 90:          # 'A'..'Z'
        return o - 65 + 10
    if o < 128:
        return -1
    return unicodedata.decimal(ch, -1)


def _from_digits(digits, base):
    """Convert a list of digit values (most significant first) to an int.

    Uses divide and conquer so that large inputs are handled with Python's
    own multiplication, avoiding quadratic cost on long strings.
    """
    n = len(digits)
    if n <= 64:
        v = 0
        for x in digits:
            v = v * base + x
        return v
    mid = n // 2
    hi = _from_digits(digits[:mid], base)
    lo = _from_digits(digits[mid:], base)
    return hi * (base ** (n - mid)) + lo


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")
    if not isinstance(base, int):
        raise TypeError("'base' must be an integer")
    if base != 0 and (base < 2 or base > 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    # Strip leading/trailing whitespace (same predicate as str.strip()).
    n = len(s)
    i = 0
    while i < n and s[i].isspace():
        i += 1
    j = n
    while j > i and s[j - 1].isspace():
        j -= 1
    body = s[i:j]
    m = len(body)

    def at(k):
        # Character at index k, or '' past the end (safe for tuple membership).
        return body[k] if k < m else ''

    # Optional sign.
    pos = 0
    neg = False
    if pos < m and body[pos] in ('+', '-'):
        neg = body[pos] == '-'
        pos += 1

    # Base selection and prefix handling.
    error_if_nonzero = False
    if base == 0:
        if at(pos) != '0':
            base = 10
        elif at(pos + 1) in ('x', 'X'):
            base = 16
        elif at(pos + 1) in ('o', 'O'):
            base = 8
        elif at(pos + 1) in ('b', 'B'):
            base = 2
        else:
            # Legacy C-style leading zero: only zero is allowed.
            error_if_nonzero = True
            base = 10

    if at(pos) == '0' and (
        (base == 16 and at(pos + 1) in ('x', 'X')) or
        (base == 8 and at(pos + 1) in ('o', 'O')) or
        (base == 2 and at(pos + 1) in ('b', 'B'))
    ):
        pos += 2
        # One underscore is allowed directly after the prefix.
        if at(pos) == '_':
            pos += 1

    # May not start with an underscore (after sign/prefix).
    if at(pos) == '_':
        raise ValueError(f"invalid literal for int() with base {base}: {s!r}")

    # Scan digits: single underscores allowed only between digits.
    digits = []
    prev = ''
    k = pos
    while k < m:
        ch = body[k]
        if ch == '_':
            if prev == '_':
                raise ValueError(f"invalid literal for int() with base {base}: {s!r}")
        else:
            v = _digit_value(ch)
            if v < 0 or v >= base:
                break
            digits.append(v)
        prev = ch
        k += 1

    if k != m:
        raise ValueError(f"invalid literal for int() with base {base}: {s!r}")
    if prev == '_':
        raise ValueError(f"invalid literal for int() with base {base}: {s!r}")
    if not digits:
        raise ValueError(f"invalid literal for int() with base {base}: {s!r}")

    # Base 0: a leading zero followed by other digits is invalid (e.g. "010").
    if error_if_nonzero and any(digits):
        raise ValueError(f"invalid literal for int() with base 0: {s!r}")

    # Digit-count limit (CPython 3.11 applies it to non-power-of-two bases).
    if (base & (base - 1)) != 0 and len(digits) > _MAX_STR_DIGITS:
        raise ValueError(
            f"Exceeds the limit ({_MAX_STR_DIGITS} digits) for integer string conversion"
        )

    value = _from_digits(digits, base)
    return -value if neg else value
