"""
parse_int(s, base=10): a reimplementation of CPython 3.11's int(str, base),
written without int(), float(), eval, exec, ast, decimal or fractions.

It follows CPython 3.11's two steps:

1. _PyUnicode_TransformDecimalAndSpaceToASCII
   - Every character below U+007F is kept unchanged.
   - Every other whitespace character (str.isspace()) becomes ' '.
   - Every other Unicode decimal digit becomes its ASCII digit.
   - Anything else becomes '?' and the string ends there.

2. PyLong_FromString on the resulting ASCII text.
   - Only C-locale whitespace (space, \\t, \\n, \\v, \\f, \\r) is skipped.
     ASCII \\x1c-\\x1f are therefore rejected, exactly as in CPython,
     even though str.strip() would remove them.
   - It also applies the sign, prefix, underscore and base-0 rules, and
     the int max-str-digits limit for bases that are not powers of two.
"""

import operator
import sys
import unicodedata

__all__ = ["parse_int"]

_C_SPACE = frozenset(" \t\n\v\f\r")


def _digit_value(c):
    """Mirror of CPython's _PyLong_DigitValue table (37 means 'not a digit')."""
    if not c:
        return 37
    o = ord(c)
    if 48 <= o <= 57:
        return o - 48
    if 97 <= o <= 122:
        return o - 87
    if 65 <= o <= 90:
        return o - 55
    return 37


def _convert(vals, base):
    """Turn a list of digit values into a non-negative integer."""
    n = len(vals)
    if n <= 48:
        v = 0
        for d in vals:
            v = v * base + d
        return v
    half = n // 2
    hi = _convert(vals[: n - half], base)
    lo = _convert(vals[n - half:], base)
    return hi * (base ** half) + lo


def _max_str_digits():
    getter = getattr(sys, "get_int_max_str_digits", None)
    if getter is None:
        return 0
    try:
        return getter()
    except Exception:
        return 0


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")

    base = operator.index(base)
    if (base != 0 and base < 2) or base > 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    orig_base = base

    def fail():
        r = repr(s)
        if len(r) > 200:
            r = r[:200]
        return ValueError(
            "invalid literal for int() with base %d: %s" % (orig_base, r)
        )

    # Step 1: _PyUnicode_TransformDecimalAndSpaceToASCII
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
    t = "".join(out)

    # PyLong_FromString stops at the first NUL.
    # PyLong_FromUnicodeObject then sees unconsumed input, so it fails.
    if "\0" in t:
        raise fail()

    n = len(t)

    def at(i):
        return t[i] if i < n else ""

    # Step 2: PyLong_FromString
    i = 0
    while i < n and t[i] in _C_SPACE:
        i += 1

    sign = 1
    if at(i) == "+":
        i += 1
    elif at(i) == "-":
        sign = -1
        i += 1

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
            # Old C-style octal literals are invalid, unless the value is zero.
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

    # The digits may not start with an underscore.
    if at(i) == "_":
        raise fail()

    vals = []
    prev = ""
    while i < n:
        c = t[i]
        if c == "_":
            # Two underscores in a row are not allowed.
            if prev == "_":
                raise fail()
        else:
            dv = _digit_value(c)
            if dv >= base:
                break
            vals.append(dv)
        prev = c
        i += 1

    # A trailing underscore is not allowed.
    if prev == "_":
        raise fail()

    # There must be at least one digit.
    if not vals:
        raise fail()

    # 3.11 limit on decimal-like conversions (bases that are not powers of two).
    if base & (base - 1):
        limit = _max_str_digits()
        if limit > 0 and len(vals) > limit:
            raise ValueError(
                "Exceeds the limit (%d digits) for integer string conversion: "
                "value has %d digits; use sys.set_int_max_str_digits() "
                "to increase the limit" % (limit, len(vals))
            )

    value = _convert(vals, base)

    if error_if_nonzero and value != 0:
        raise fail()

    while i < n and t[i] in _C_SPACE:
        i += 1
    if i != n:
        raise fail()

    return -value if sign < 0 else value
