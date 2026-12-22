"""Re-implementation of Python 3.11's ``int(s, base)`` for ``str`` arguments.

It follows CPython's algorithm: ``_PyUnicode_TransformDecimalAndSpaceToASCII``
followed by ``PyLong_FromString``.

Known deviation: CPython truncates very long strings in the error message.
This module always uses the full ``repr()``.
"""

import operator
import sys
import unicodedata

__all__ = ["parse_int"]

# Characters accepted by CPython's Py_ISSPACE (ASCII only).
_ASCII_SPACE = frozenset(" \t\n\v\f\r")


def _digit_value(c):
    """Value of an ASCII character as a digit (like _PyLong_DigitValue)."""
    if "0" <= c <= "9":
        return ord(c) - 48
    if "a" <= c <= "z":
        return ord(c) - 87
    if "A" <= c <= "Z":
        return ord(c) - 55
    return 37


def _transform(s):
    """Mimic _PyUnicode_TransformDecimalAndSpaceToASCII.

    Characters below 127 are kept as they are. Others become ' ' if they are
    whitespace, or '0'..'9' if they are decimal digits. Anything else becomes
    '?', which can never be parsed, and conversion stops there.
    """
    out = []
    for ch in s:
        if ord(ch) < 127:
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


def _convert(vals, base):
    """Convert a list of digit values to an integer (divide and conquer)."""
    n = len(vals)
    if n <= 40:
        r = 0
        for v in vals:
            r = r * base + v
        return r
    mid = n // 2
    left = _convert(vals[:mid], base)
    right = _convert(vals[mid:], base)
    return left * base ** (n - mid) + right


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")
    base = operator.index(base)
    if (base != 0 and base < 2) or base > 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    orig_base = base

    def fail():
        raise ValueError(
            "invalid literal for int() with base %d: %r" % (orig_base, s)
        )

    t = _transform(s)
    # Embedded NUL ends the C string early, which then fails the length check.
    # The truncation at '?' likewise always leads to an error.
    n = len(t)
    i = 0

    # Leading whitespace.
    while i < n and t[i] in _ASCII_SPACE:
        i += 1

    # Optional sign.
    sign = 1
    if i < n and t[i] == "+":
        i += 1
    elif i < n and t[i] == "-":
        sign = -1
        i += 1

    def at(k):
        return t[k] if k < n else "\0"

    # Base 0: detect the base from the prefix.
    error_if_nonzero = False
    if base == 0:
        c0, c1 = at(i), at(i + 1)
        if c0 != "0":
            base = 10
        elif c1 in "xX":
            base = 16
        elif c1 in "oO":
            base = 8
        elif c1 in "bB":
            base = 2
        else:
            # Old C-style octal literal: only allowed if the value is zero.
            error_if_nonzero = True
            base = 10

    # Skip a matching prefix, plus one optional underscore after it.
    c0, c1 = at(i), at(i + 1)
    if c0 == "0" and (
        (base == 16 and c1 in "xX")
        or (base == 8 and c1 in "oO")
        or (base == 2 and c1 in "bB")
    ):
        i += 2
        if at(i) == "_":
            i += 1

    # The digits may not start with an underscore.
    if at(i) == "_":
        fail()

    # Scan the digits, with single underscores allowed between them.
    vals = []
    prev = "\0"
    while i < n:
        c = t[i]
        if c == "_":
            if prev == "_":
                fail()
        else:
            v = _digit_value(c)
            if v >= base:
                break
            vals.append(v)
        prev = c
        i += 1

    if prev == "_":
        fail()  # trailing underscore
    if not vals:
        fail()  # no digits at all

    # Python 3.11 limit on decimal-ish conversions (not for power-of-2 bases).
    if base & (base - 1):
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        if get_limit is not None:
            limit = get_limit()
            if limit > 0 and len(vals) > limit:
                raise ValueError(
                    "Exceeds the limit (%d digits) for integer string "
                    "conversion: value has %d digits; use "
                    "sys.set_int_max_str_digits() to increase the limit"
                    % (limit, len(vals))
                )

    value = _convert(vals, base)

    if error_if_nonzero and value != 0:
        fail()

    # Trailing whitespace, then the string must end.
    while i < n and t[i] in _ASCII_SPACE:
        i += 1
    if i != n:
        fail()
    # A '?' or NUL in the transformed string means the input was invalid.
    if len(t) != len(s) or "\0" in t:
        fail()

    return sign * value
