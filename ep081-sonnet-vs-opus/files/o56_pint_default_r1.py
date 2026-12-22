import operator
import sys
import unicodedata

# The only ASCII characters that int() treats as whitespace.
_ASCII_SPACE = " \t\n\r\v\f"

_DIGITS = {}
for _i, _c in enumerate("0123456789abcdefghijklmnopqrstuvwxyz"):
    _DIGITS[_c] = _i
    _DIGITS[_c.upper()] = _i

_PREFIXES = {"x": 16, "X": 16, "o": 8, "O": 8, "b": 2, "B": 2}


def _to_ascii(s: str) -> str:
    """Map non-ASCII whitespace to ' ' and Unicode decimals to '0'..'9'."""
    if s.isascii():
        return s
    out = []
    for ch in s:
        if ord(ch) < 127:
            out.append(ch)
        elif ch.isspace():
            out.append(" ")
        else:
            d = unicodedata.decimal(ch, -1)
            out.append("?" if d < 0 else "0123456789"[d])
    return "".join(out)


def _combine(values: list, base: int) -> int:
    """Convert digit values (most significant first) to an integer."""
    chunk = 64
    parts = []
    end = len(values)
    while end > 0:
        acc = 0
        for v in values[max(0, end - chunk):end]:
            acc = acc * base + v
        parts.append(acc)
        end -= chunk
    # parts is least significant first; merge neighbours pairwise.
    power = base ** chunk
    while len(parts) > 1:
        merged = []
        for i in range(0, len(parts), 2):
            if i + 1 < len(parts):
                merged.append(parts[i] + parts[i + 1] * power)
            else:
                merged.append(parts[i])
        parts = merged
        if len(parts) > 1:
            power *= power
    return parts[0]


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")
    base = operator.index(base)
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    def invalid() -> ValueError:
        return ValueError(
            f"invalid literal for int() with base {base}: {s!r}"
        )

    text = _to_ascii(s).strip(_ASCII_SPACE)

    negative = False
    if text[:1] in ("+", "-"):
        negative = text[0] == "-"
        text = text[1:]

    prefix_base = 0
    if len(text) >= 2 and text[0] == "0":
        prefix_base = _PREFIXES.get(text[1], 0)

    radix = base
    must_be_zero = False
    if base == 0:
        if prefix_base:
            radix = prefix_base
        else:
            radix = 10
            must_be_zero = text[:1] == "0"

    if prefix_base and prefix_base == radix:
        text = text[2:]
        if text[:1] == "_":
            text = text[1:]

    if not text or text[0] == "_" or text[-1] == "_" or "__" in text:
        raise invalid()

    values = []
    for ch in text:
        if ch == "_":
            continue
        v = _DIGITS.get(ch, 99)
        if v >= radix:
            raise invalid()
        values.append(v)

    # Python's length limit applies only to non-power-of-two bases.
    if radix & (radix - 1):
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        limit = get_limit() if get_limit is not None else 0
        if limit > 0 and len(values) > limit:
            raise ValueError(
                f"Exceeds the limit ({limit} digits) for integer string "
                f"conversion: value has {len(values)} digits"
            )

    result = _combine(values, radix)
    if must_be_zero and result != 0:
        raise invalid()
    return -result if negative else result
