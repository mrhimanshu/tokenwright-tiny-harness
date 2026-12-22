"""Re-implementation of Python 3.11's ``int(s, base)`` for ``str`` arguments.

It mirrors CPython's ``_PyLong_FromUnicodeObject`` and ``PyLong_FromString``
without calling ``int()`` or any other numeric parser.
"""

import operator
import sys
import unicodedata

__all__ = ["parse_int"]

_ASCII_SPACE = frozenset(" \t\n\v\f\r")

# Digit value for each ASCII character, as in CPython's _PyLong_DigitValue.
# Anything that is not a valid digit gets the value 37.
_DIGIT_VALUE = {}
for _i in range(10):
    _DIGIT_VALUE[chr(48 + _i)] = _i
for _i in range(26):
    _DIGIT_VALUE[chr(97 + _i)] = 10 + _i
    _DIGIT_VALUE[chr(65 + _i)] = 10 + _i
del _i


def _transform(s):
    """Mimic CPython's _PyUnicode_TransformDecimalAndSpaceToASCII.

    Characters below 127 are kept as they are. A non-ASCII whitespace
    character becomes a space. A non-ASCII decimal digit becomes the
    matching ASCII digit. Any other character becomes '?' (which can never
    be valid) and the rest of the string is dropped.
    """
    out = []
    for ch in s:
        o = ord(ch)
        if o < 127:
            out.append(ch)
        elif ch.isspace():
            out.append(" ")
        else:
            d = unicodedata.decimal(ch, -1)
            if d < 0:
                out.append("?")
                break
            out.append(chr(48 + d))
    return "".join(out)


def _max_str_digits():
    getter = getattr(sys, "get_int_max_str_digits", None)
    if getter is None:
        return 0
    try:
        return getter()
    except Exception:
        return 0


def _error(s, base):
    return ValueError(
        "invalid literal for int() with base %d: %r" % (base, s)
    )


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")
    base = operator.index(base)
    if (base != 0 and base < 2) or base > 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")
    orig_base = base

    t = _transform(s)
    n = len(t)

    def at(k):
        return t[k] if k < n else ""

    i = 0
    # Leading whitespace (ASCII set; non-ASCII spaces were mapped to ' ').
    while i < n and t[i] in _ASCII_SPACE:
        i += 1

    sign = 1
    c = at(i)
    if c == "+":
        i += 1
    elif c == "-":
        i += 1
        sign = -1

    error_if_nonzero = False
    if base == 0:
        c0, c1 = at(i), at(i + 1)
        if c0 != "0":
            base = 10
        elif c1 in ("x", "X"):
            base = 16
        elif c1 in ("o", "O"):
            base = 8
        elif c1 in ("b", "B"):
            base = 2
        else:
            # An "old" C-style octal literal is invalid, unless it is zero.
            error_if_nonzero = True
            base = 10

    if at(i) == "0":
        c1 = at(i + 1)
        if ((base == 16 and c1 in ("x", "X")) or
                (base == 8 and c1 in ("o", "O")) or
                (base == 2 and c1 in ("b", "B"))):
            i += 2
            # One underscore is allowed right after the prefix.
            if at(i) == "_":
                i += 1

    if at(i) == "_":
        # The digits may not start with an underscore.
        raise _error(s, orig_base)

    # Scan the digits.
    digit_vals = []
    prev = ""
    while i < n:
        c = t[i]
        if c == "_":
            if prev == "_":
                raise _error(s, orig_base)
        else:
            d = _DIGIT_VALUE.get(c, 37)
            if d >= base:
                break
            digit_vals.append(d)
        prev = c
        i += 1

    if prev == "_":
        # A trailing underscore is not allowed.
        raise _error(s, orig_base)
    if not digit_vals:
        raise _error(s, orig_base)

    # Limit on the number of digits for bases that are not powers of two.
    if base & (base - 1):
        ndigits = len(digit_vals)
        if ndigits > 640:
            limit = _max_str_digits()
            if limit > 0 and ndigits > limit:
                raise ValueError(
                    "Exceeds the limit (%d digits) for integer string "
                    "conversion: value has %d digits; use "
                    "sys.set_int_max_str_digits() to increase the limit"
                    % (limit, ndigits)
                )

    # Trailing whitespace, after which the string must end.
    while i < n and t[i] in _ASCII_SPACE:
        i += 1
    if i != n:
        raise _error(s, orig_base)

    value = _digits_to_int(digit_vals, base)

    if error_if_nonzero and value != 0:
        raise _error(s, orig_base)

    return -value if sign < 0 else value


def _digits_to_int(digits, base):
    """Turn a list of digit values into an integer (divide and conquer)."""
    n = len(digits)
    if n <= 64:
        v = 0
        for d in digits:
            v = v * base + d
        return v
    # Split into chunks, then combine them pairwise.
    chunk = 32
    parts = []
    for start in range(0, n, chunk):
        v = 0
        for d in digits[start:start + chunk]:
            v = v * base + d
        parts.append((v, len(digits[start:start + chunk])))
    while len(parts) > 1:
        merged = []
        for k in range(0, len(parts) - 1, 2):
            (hv, _hl), (lv, ll) = parts[k], parts[k + 1]
            merged.append((hv * base ** ll + lv, _hl + ll))
        if len(parts) % 2:
            merged.append(parts[-1])
        parts = merged
    return parts[0][0]
