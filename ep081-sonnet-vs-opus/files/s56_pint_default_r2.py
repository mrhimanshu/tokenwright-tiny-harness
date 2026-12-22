"""A pure-Python reimplementation of int(s, base) for str arguments (CPython 3.11)."""

import operator
import sys
import unicodedata

__all__ = ["parse_int"]

# Whitespace accepted by CPython's integer parser among ASCII characters.
# Note that U+001C..U+001F are deliberately absent, as in CPython.
_ASCII_SPACE = " \t\n\v\f\r"

_DIGIT_VALUES = {c: i for i, c in enumerate("0123456789abcdefghijklmnopqrstuvwxyz")}
_DIGIT_VALUES.update(
    {c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ", start=10)}
)

_PREFIXES = {"x": 16, "X": 16, "o": 8, "O": 8, "b": 2, "B": 2}


def _to_ascii(s: str) -> str:
    """Map Unicode whitespace to ' ' and Unicode decimal digits to '0'..'9'."""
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
            # "?" is never valid, so it forces a ValueError later.
            out.append("?" if value is None else "0123456789"[value])
    return "".join(out)


def _combine(values: list[int], base: int) -> int:
    """Turn a list of digit values (most significant first) into an integer."""
    # Merge neighbouring pairs repeatedly. This avoids the quadratic cost of
    # multiplying a huge accumulator once for every digit.
    weight = base
    while len(values) > 1:
        if len(values) % 2:
            values.insert(0, 0)
        values = [
            high * weight + low
            for high, low in zip(values[::2], values[1::2])
        ]
        weight *= weight
    return values[0]


def parse_int(s: str, base: int = 10) -> int:
    """Return the same result as int(s, base) for a str argument."""
    if not isinstance(s, str):
        raise TypeError("parse_int() requires a str argument")
    base = operator.index(base)
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    original_base = base
    error = f"invalid literal for int() with base {original_base}: {s!r}"
    text = _to_ascii(s).strip(_ASCII_SPACE)

    sign = 1
    pos = 0
    if text.startswith(("+", "-")):
        if text[0] == "-":
            sign = -1
        pos = 1

    prefix_base = None
    if text[pos:pos + 1] == "0":
        prefix_base = _PREFIXES.get(text[pos + 1:pos + 2])

    # With base 0, a leading zero without a prefix is only valid for zero.
    must_be_zero = False
    if base == 0:
        if prefix_base is not None:
            base = prefix_base
        else:
            must_be_zero = text[pos:pos + 1] == "0"
            base = 10

    if prefix_base == base:
        pos += 2
        if text[pos:pos + 1] == "_":
            pos += 1

    body = text[pos:]
    if (
        not body
        or body.startswith("_")
        or body.endswith("_")
        or "__" in body
    ):
        raise ValueError(error)

    values = []
    for ch in body:
        if ch == "_":
            continue
        value = _DIGIT_VALUES.get(ch)
        if value is None or value >= base:
            raise ValueError(error)
        values.append(value)

    # The length limit applies only to bases that are not powers of two.
    if base & (base - 1):
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        limit = get_limit() if get_limit else 0
        if limit and len(values) > limit:
            raise ValueError(
                f"Exceeds the limit ({limit} digits) for integer string "
                f"conversion: value has {len(values)} digits"
            )

    if must_be_zero and any(values):
        raise ValueError(error)

    return sign * _combine(values, base)
