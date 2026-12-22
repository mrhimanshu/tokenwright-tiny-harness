import sys
import unicodedata


def _digit_value(c):
    if "0" <= c <= "9":
        return ord(c) - 48
    if "a" <= c <= "z":
        return ord(c) - 87
    if "A" <= c <= "Z":
        return ord(c) - 55
    return 99


def parse_int(s: str, base: int = 10) -> int:
    if base != 0 and not (2 <= base <= 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")

    # Transform like CPython: whitespace -> ' ', Unicode decimal digits -> ASCII,
    # other non-ASCII characters -> '?'
    out = []
    for ch in s:
        if ch.isspace():
            out.append(" ")
        elif ord(ch) < 128:
            out.append(ch)
        else:
            d = unicodedata.decimal(ch, None)
            out.append(str(d) if d is not None else "?")
    t = "".join(out).strip(" ")

    def err():
        raise ValueError("invalid literal for int() with base %r: %r" % (base, s))

    if not t:
        err()

    neg = False
    if t[0] in "+-":
        neg = t[0] == "-"
        t = t[1:]

    rest = t
    prefixes = {"x": 16, "o": 8, "b": 2}
    require_zero = False
    b = base
    if b == 0:
        if rest[:1] != "0":
            b = 10
        else:
            nxt = rest[1:2].lower()
            if nxt and nxt in prefixes:
                b = prefixes[nxt]
            else:
                b = 10
                require_zero = True

    if b in (16, 8, 2) and rest[:1] == "0" and len(rest) >= 2:
        letter = {16: "x", 8: "o", 2: "b"}[b]
        if rest[1].lower() == letter:
            rest = rest[2:]
            if rest[:1] == "_":
                rest = rest[1:]

    if not rest or rest[0] == "_":
        err()

    prev = ""
    digits = 0
    vals = []
    for c in rest:
        if c == "_":
            if prev == "_":
                err()
        else:
            v = _digit_value(c)
            if v >= b:
                err()
            vals.append(v)
            digits += 1
        prev = c
    if prev == "_" or digits == 0:
        err()

    if b & (b - 1) != 0:
        getter = getattr(sys, "get_int_max_str_digits", None)
        limit = getter() if getter is not None else 4300
        if limit > 0 and digits > limit:
            raise ValueError(
                "Exceeds the limit (%d digits) for integer string conversion" % limit
            )

    value = 0
    for v in vals:
        value = value * b + v

    if require_zero and value != 0:
        err()

    return -value if neg else value
