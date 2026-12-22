"""A pure-Python reimplementation of int(s, base) for str arguments (CPython 3.11)."""

import operator
import sys
import unicodedata

# ASCII characters that CPython's integer parser treats as whitespace.
# U+001C..U+001F are deliberately absent: str.strip() removes them, int() doesn't.
_ASCII_SPACE = " \t\n\v\f\r"

_ASCII_DIGITS = {c: v for v, c in enumerate("0123456789abcdefghijklmnopqrstuvwxyz")}
_ASCII_DIGITS.update({c.upper(): v for c, v in list(_ASCII_DIGITS.items())})

_PREFIXES = {"x": 16, "X": 16, "o": 8, "O": 8, "b": 2, "B": 2}


def _to_ascii(ch: str) -> str:
    """Map non-ASCII whitespace and decimal digits to their ASCII equivalents."""
    if ord(ch) < 127:
        return ch
    if ch.isspace():
        return " "
    value = unicodedata.decimal(ch, None)
    if value is None:
        return "?"  # never valid in an integer literal
    return "0123456789"[value]


def parse_int(s: str, base: int = 10) -> int:
    """Return the same result as int(s, base), for a str argument s."""
    if not isinstance(s, str):
        raise TypeError("parse_int() requires a str argument")
    base = operator.index(base)
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    error = f"invalid literal for int() with base {base}: {s!r}"
    text = "".join(map(_to_ascii, s)).strip(_ASCII_SPACE)

    sign = 1
    if text[:1] in ("+", "-"):
        if text[0] == "-":
            sign = -1
        text = text[1:]

    # Base detection and prefix handling.
    prefix_base = _PREFIXES.get(text[1:2]) if text[:1] == "0" else None
    must_be_zero = False
    if base == 0:
        if prefix_base is not None:
            base = prefix_base
        else:
            base = 10
            # A leading zero without a prefix is only allowed for zero itself.
            must_be_zero = text[:1] == "0"
    if prefix_base == base:
        text = text[2:]
        if text[:1] == "_":
            text = text[1:]

    # Underscores may only appear singly, between two digits.
    groups = text.split("_")
    if not all(groups):
        raise ValueError(error)
    digits = "".join(groups)

    values = []
    for ch in digits:
        value = _ASCII_DIGITS.get(ch)
        if value is None or value >= base:
            raise ValueError(error)
        values.append(value)

    # The integer string length limit applies only to non-power-of-2 bases.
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

    result = 0
    for value in values:
        result = result * base + value
    return sign * result
