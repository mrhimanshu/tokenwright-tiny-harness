import operator
import sys
import unicodedata

_ASCII_SPACE = " \t\n\v\f\r"
_DIGIT_VALUES = {c: i for i, c in enumerate("0123456789abcdefghijklmnopqrstuvwxyz")}
_DIGIT_VALUES.update({c.upper(): v for c, v in list(_DIGIT_VALUES.items())})
_PREFIX_BASES = {"x": 16, "X": 16, "o": 8, "O": 8, "b": 2, "B": 2}
_LIMIT_THRESHOLD = 640  # CPython never applies the length limit below this


def _normalize(s: str) -> str:
    """Map non-ASCII whitespace to ' ' and Unicode decimal digits to '0'-'9'."""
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


def _combine(digits: list, base: int) -> int:
    """Convert digit values (most significant first) by pairwise merging."""
    while len(digits) > 1:
        if len(digits) % 2:
            digits.insert(0, 0)
        digits = [
            digits[i] * base + digits[i + 1] for i in range(0, len(digits), 2)
        ]
        base *= base
    return digits[0]


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")
    base = operator.index(base)
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    def invalid() -> ValueError:
        return ValueError(
            f"invalid literal for int() with base {original_base}: {s!r}"
        )

    original_base = base
    text = _normalize(s).strip(_ASCII_SPACE)

    negative = False
    if text[:1] in ("+", "-"):
        negative = text[0] == "-"
        text = text[1:]

    prefix_base = None
    if text[:1] == "0" and len(text) > 1:
        prefix_base = _PREFIX_BASES.get(text[1])

    must_be_zero = False
    if base == 0:
        if prefix_base is not None:
            base = prefix_base
        else:
            base = 10
            # Base 0 forbids leading zeros unless the value is zero.
            must_be_zero = text[:1] == "0"

    if prefix_base is not None and prefix_base == base:
        text = text[2:]
        if text[:1] == "_":  # one underscore may follow the prefix
            text = text[1:]

    if not text or text[0] == "_" or text[-1] == "_" or "__" in text:
        raise invalid()

    digits = []
    for ch in text:
        if ch == "_":
            continue
        value = _DIGIT_VALUES.get(ch, 36)
        if value >= base:
            raise invalid()
        digits.append(value)

    # Length limit on conversions in bases that are not powers of two.
    if base & (base - 1) and len(digits) > _LIMIT_THRESHOLD:
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        limit = get_limit() if get_limit is not None else 0
        if 0 < limit < len(digits):
            raise ValueError(
                f"Exceeds the limit ({limit} digits) for integer string "
                f"conversion: value has {len(digits)} digits; use "
                "sys.set_int_max_str_digits() to increase the limit"
            )

    result = _combine(digits, base)
    if must_be_zero and result != 0:
        raise invalid()
    return -result if negative else result
