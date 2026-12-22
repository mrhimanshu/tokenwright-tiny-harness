import sys
import unicodedata


def _digit_value(ch):
    o = ord(ch)
    if o < 128:
        if 48 <= o <= 57:
            return o - 48
        if 97 <= o <= 122:
            return o - 97 + 10
        if 65 <= o <= 90:
            return o - 65 + 10
        return None
    return unicodedata.decimal(ch, None)


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() requires a str")
    if not isinstance(base, int):
        raise TypeError("base must be an integer")
    if base != 0 and not (2 <= base <= 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    t = s.strip()
    neg = False
    if t[:1] == '+':
        t = t[1:]
    elif t[:1] == '-':
        neg = True
        t = t[1:]
    if not t:
        raise ValueError("invalid literal for int()")

    zero_only = False
    if base == 0:
        if t[0] == '0' and len(t) > 1:
            c = t[1]
            if c in 'xX':
                base = 16
            elif c in 'oO':
                base = 8
            elif c in 'bB':
                base = 2
            else:
                base = 10
                zero_only = True
        else:
            base = 10

    if len(t) >= 2 and t[0] == '0':
        c = t[1]
        if ((base == 16 and c in 'xX') or
                (base == 8 and c in 'oO') or
                (base == 2 and c in 'bB')):
            t = t[2:]
            if t[:1] == '_':
                t = t[1:]

    if not t:
        raise ValueError("invalid literal for int()")

    digits = []
    prev_us = True  # disallows leading underscore / double underscore
    for ch in t:
        if ch == '_':
            if prev_us:
                raise ValueError("invalid literal for int()")
            prev_us = True
        else:
            d = _digit_value(ch)
            if d is None or d >= base:
                raise ValueError("invalid literal for int()")
            digits.append(d)
            prev_us = False
    if prev_us or not digits:
        raise ValueError("invalid literal for int()")

    if base & (base - 1) != 0:
        getter = getattr(sys, "get_int_max_str_digits", None)
        limit = getter() if getter is not None else 4300
        if limit > 0 and len(digits) > limit:
            raise ValueError("Exceeds the limit for integer string conversion")

    n = 0
    for d in digits:
        n = n * base + d

    if zero_only and n != 0:
        raise ValueError("invalid literal for int()")

    return -n if neg else n
