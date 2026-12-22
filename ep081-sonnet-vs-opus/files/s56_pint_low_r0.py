"""A pure-Python reimplementation of int(str, base) as in CPython 3.11."""

import operator
import sys
import unicodedata

# Whitespace recognised by CPython's integer parser among ASCII characters.
# Note: \x1c-\x1f are deliberately absent (int() rejects them).
_ASCII_SPACE = " \t\n\v\f\r"

_DIGIT_VALUES = {c: v for v, c in enumerate("0123456789abcdefghijklmnopqrstuvwxyz")}
_DIGIT_VALUES.update(
    {c: v for v, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 10)}
)


def _to_ascii(s: str) -> str:
    """Map non-ASCII whitespace to ' ' and Unicode decimals to '0'-'9'."""
    if s.isascii():
        return s
    out = []
    for ch in s:
        if ord(ch) < 127:
            out.append(ch)
        elif ch.isspace():
            out.append(" ")
        else:
            value = unicodedata.decimal(ch, None)
            # '?' is never valid, so it guarantees a ValueError later.
            out.append("?" if value is None else "0123456789"[value])
    return "".join(out)


def _convert(digits: list, base: int) -> int:
    """Combine digit values (most significant first), divide and conquer."""
    if len(digits) <= 64:
        result = 0
        for d in digits:
            result = result * base + d
        return result
    mid = len(digits) // 2
    high = _convert(digits[:mid], base)
    low = _convert(digits[mid:], base)
    return high * base ** (len(digits) - mid) + low


def parse_int(s: str, base: int = 10) -> int:
    """Return the same result as int(s, base) for a str argument."""
    base = operator.index(base)
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() arg 2 must be >= 2 and <= 36, or 0")

    original_base = base
    error = f"invalid literal for int() with base {original_base}: {s!r}"
    text = _to_ascii(s).strip(_ASCII_SPACE)

    sign = 1
    if text[:1] in ("+", "-"):
        if text[0] == "-":
            sign = -1
        text = text[1:]

    prefix = text[:2].lower()
    must_be_zero = False
    if base == 0:
        if prefix == "0x":
            base = 16
        elif prefix == "0o":
            base = 8
        elif prefix == "0b":
            base = 2
        else:
            base = 10
            # A leading zero without a prefix is only allowed for zero.
            must_be_zero = text[:1] == "0"

    if (base, prefix) in ((16, "0x"), (8, "0o"), (2, "0b")):
        text = text[2:]
        # One underscore may follow the prefix.
        if text[:1] == "_":
            text = text[1:]

    # Splitting on '_' yields an empty group for an empty string,
    # or for a leading, trailing or doubled underscore.
    groups = text.split("_")
    if not all(groups):
        raise ValueError(error)

    digits = []
    for group in groups:
        for ch in group:
            value = _DIGIT_VALUES.get(ch)
            if value is None or value >= base:
                raise ValueError(error)
            digits.append(value)

    # Integer string length limit (only for non-power-of-two bases).
    if base & (base - 1):
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        limit = get_limit() if get_limit else 0
        if limit and len(digits) > limit:
            raise ValueError(
                f"Exceeds the limit ({limit} digits) for integer string conversion"
            )

    if must_be_zero and any(digits):
        raise ValueError(error)

    return sign * _convert(digits, base)
