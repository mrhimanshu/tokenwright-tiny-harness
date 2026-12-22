"""
parse_int(s, base=10): a pure-Python reimplementation of Python 3.11's
int(str, base) semantics, without calling int(), float(), eval, exec,
ast, decimal or fractions.
"""

import unicodedata

# CPython 3.11 default for sys.int_info / sys.get_int_max_str_digits().
_MAX_STR_DIGITS = 4300

_PREFIX_BASES = {'x': 16, 'o': 8, 'b': 2}


def _digit_value(ch):
    """Return the numeric value of one character as a digit, or None.

    ASCII letters a-z / A-Z give 10..35 (case-insensitive).
    Any Unicode decimal digit (category Nd, e.g. Arabic-Indic) gives its value.
    Anything else is not a digit.
    """
    if 'a' <= ch <= 'z':
        return ord(ch) - ord('a') + 10
    if 'A' <= ch <= 'Z':
        return ord(ch) - ord('A') + 10
    return unicodedata.decimal(ch, None)


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")
    if not isinstance(base, int):
        raise TypeError("'base' must be an integer")
    if base != 0 and not (2 <= base <= 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    # Leading and trailing whitespace (same set CPython's int() strips).
    t = s.strip()
    if not t:
        raise ValueError(f"invalid literal for int() with base {base}: {s!r}")

    # Optional single sign.
    neg = False
    body = t
    if body[:1] in ('+', '-'):
        neg = body[0] == '-'
        body = body[1:]

    # Optional base prefix (0x / 0o / 0b, case-insensitive).
    prefixed = False
    eff = base
    if len(body) >= 2 and body[0] == '0' and body[1] in 'xXoObB':
        p = _PREFIX_BASES[body[1].lower()]
        if base == 0 or base == p:
            eff = p
            prefixed = True
            body = body[2:]
    if base == 0 and not prefixed:
        eff = 10

    if not body:
        raise ValueError(f"invalid literal for int() with base {base}: {s!r}")

    # Collect digit values, validating underscores.
    # Rules: underscores only between digits, or a single one directly
    # after a base prefix; no leading (without prefix), trailing, or doubled ones.
    digits = []
    for idx, ch in enumerate(body):
        if ch == '_':
            if idx == 0:
                if not prefixed:
                    raise ValueError(f"invalid literal for int() with base {base}: {s!r}")
            elif body[idx - 1] == '_':
                raise ValueError(f"invalid literal for int() with base {base}: {s!r}")
            continue
        d = _digit_value(ch)
        if d is None or d >= eff:
            raise ValueError(f"invalid literal for int() with base {base}: {s!r}")
        digits.append(d)

    if body[-1] == '_':
        raise ValueError(f"invalid literal for int() with base {base}: {s!r}")

    # Base 0 without prefix: a leading zero is only allowed if all digits are zero.
    if base == 0 and not prefixed and digits[0] == 0 and any(digits):
        raise ValueError(f"invalid literal for int() with base {base}: {s!r}")

    # Python's int/str conversion digit limit applies to non-power-of-two bases.
    is_pow2 = (eff & (eff - 1)) == 0
    if not is_pow2 and len(digits) > _MAX_STR_DIGITS:
        raise ValueError(
            f"Exceeds the limit ({_MAX_STR_DIGITS} digits) for integer string conversion"
        )

    # Accumulate the value.
    value = 0
    for d in digits:
        value = value * eff + d

    return -value if neg else value
