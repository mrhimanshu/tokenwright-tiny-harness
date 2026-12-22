"""
parse_int(s, base=10): a pure-Python reimplementation of Python 3.11's
int(s, base) for str arguments, without calling int(), float(), eval,
exec, ast, decimal, or fractions.
"""

import operator
import sys
import unicodedata

__all__ = ["parse_int"]

_PREFIX_BASES = {"x": 16, "o": 8, "b": 2}


def _digit_value(ch):
    """Return the digit value of ch in bases up to 36, or None if invalid.

    ASCII digits and letters (case-insensitive) give 0..35. Non-ASCII
    characters are accepted only if they are Unicode decimal digits (Nd),
    in which case their decimal value is returned.
    """
    o = ord(ch)
    if 48 <= o <= 57:          # '0'-'9'
        return o - 48
    if 97 <= o <= 122:         # 'a'-'z'
        return o - 87
    if 65 <= o <= 90:          # 'A'-'Z'
        return o - 55
    if o < 128:
        return None
    return unicodedata.decimal(ch, None)


def _max_str_digits():
    getter = getattr(sys, "get_int_max_str_digits", None)
    if getter is None:
        return 4300
    return getter()


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")
    base = operator.index(base)
    if base != 0 and not (2 <= base <= 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    # Leading/trailing whitespace (Unicode whitespace, as str.strip does).
    body = s.strip()
    if not body:
        raise ValueError("invalid literal for int()")

    # Optional sign.
    negative = False
    if body[0] in "+-":
        negative = body[0] == "-"
        body = body[1:]

    # Optional base prefix (case-insensitive, ASCII only).
    base_was_zero = base == 0
    prefix = False
    if len(body) >= 2 and body[0] == "0" and body[1] in "xXoObB":
        pb = _PREFIX_BASES[body[1].lower()]
        if base_was_zero:
            base = pb
            prefix = True
            body = body[2:]
        elif base == pb:
            prefix = True
            body = body[2:]

    # Base 0 without a prefix: decimal, but leading zeros are only allowed
    # if the whole number is zero.
    zero_check = False
    if base_was_zero and not prefix:
        base = 10
        zero_check = body[:1] == "0"

    # Collect digits, validating underscores.
    # An underscore may appear only between digits, or once directly after
    # a base prefix. Consecutive or trailing underscores are invalid.
    digits = []
    prev_underscore = False
    for i, ch in enumerate(body):
        if ch == "_":
            if prev_underscore:
                raise ValueError("invalid literal for int()")
            if i == 0 and not prefix:
                raise ValueError("invalid literal for int()")
            prev_underscore = True
            continue
        d = _digit_value(ch)
        if d is None or d >= base:
            raise ValueError("invalid literal for int()")
        digits.append(d)
        prev_underscore = False

    if prev_underscore or not digits:
        raise ValueError("invalid literal for int()")

    if zero_check and any(digits):
        raise ValueError("invalid literal for int() with base 0")

    # CPython's int-string digit limit applies to non-power-of-two bases.
    if base & (base - 1):
        limit = _max_str_digits()
        if limit > 0 and len(digits) > limit:
            raise ValueError(
                "Exceeds the limit (%d digits) for integer string conversion"
                % limit
            )

    # Convert digits to an integer, processing in chunks for speed.
    value = 0
    chunk = 16
    for start in range(0, len(digits), chunk):
        part = digits[start:start + chunk]
        mult = 1
        acc = 0
        for d in part:
            acc = acc * base + d
            mult *= base
        value = value * mult + acc

    return -value if negative else value
