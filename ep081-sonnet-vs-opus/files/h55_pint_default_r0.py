"""
parse_int(s, base=10): a pure-Python reimplementation of CPython 3.11's
int(str, base) parsing rules. It does not call int(), float(), eval, exec,
ast, decimal or fractions. Only unicodedata is used, to look up the decimal
value of non-ASCII Unicode digits.
"""

import operator
import unicodedata

# CPython 3.11 default limit (sys.int_info.str_digits_check_threshold / int_max_str_digits).
# It applies to non-power-of-two bases only.
_MAX_STR_DIGITS = 4300


def _bad_literal(s, base):
    return ValueError(f"invalid literal for int() with base {base}: {s!r}")


def _digit_value(c):
    """Return the digit value of a single character (letters allowed for bases > 10),
    or None if the character is not a digit or letter in any base. Underscore is
    handled by the caller."""
    if '0' <= c <= '9':
        return ord(c) - 48
    if 'a' <= c <= 'z':
        return ord(c) - 97 + 10
    if 'A' <= c <= 'Z':
        return ord(c) - 65 + 10
    if ord(c) < 128:
        return None
    # Non-ASCII: only Unicode decimal digits count (e.g. Arabic-Indic digits).
    return unicodedata.decimal(c, None)


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("int() can't convert non-string with explicit base")
    orig_base = operator.index(base)
    base = orig_base

    if base != 0 and not (2 <= base <= 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    # Strip leading/trailing whitespace (same set as str.strip()/str.isspace()).
    lo, hi = 0, len(s)
    while lo < hi and s[lo].isspace():
        lo += 1
    while hi > lo and s[hi - 1].isspace():
        hi -= 1
    t = s[lo:hi]
    n = len(t)
    p = 0

    # Optional sign.
    neg = False
    if p < n and t[p] in '+-':
        neg = (t[p] == '-')
        p += 1

    prefixed = False
    leading_zero = False

    if base == 0:
        if p < n and t[p] == '0':
            if p + 1 < n and t[p + 1] in 'xX':
                base = 16
                prefixed = True
                p += 2
            elif p + 1 < n and t[p + 1] in 'oO':
                base = 8
                prefixed = True
                p += 2
            elif p + 1 < n and t[p + 1] in 'bB':
                base = 2
                prefixed = True
                p += 2
            else:
                # Old-style C octal is not allowed; only zero-valued
                # leading-zero literals like "000" or "0_0" are accepted.
                base = 10
                leading_zero = True
        else:
            base = 10
    else:
        want = {16: 'xX', 8: 'oO', 2: 'bB'}.get(base)
        if want is not None and p + 1 < n and t[p] == '0' and t[p + 1] in want:
            prefixed = True
            p += 2

    # One underscore is allowed directly after a base prefix.
    if prefixed and p < n and t[p] == '_':
        p += 1

    body = t[p:]
    if not body or body[0] == '_':
        raise _bad_literal(s, orig_base)

    values = []
    prev_underscore = False
    for c in body:
        if c == '_':
            if prev_underscore:          # consecutive underscores
                raise _bad_literal(s, orig_base)
            prev_underscore = True
            continue
        v = _digit_value(c)
        if v is None or v >= base:
            raise _bad_literal(s, orig_base)
        values.append(v)
        prev_underscore = False

    if prev_underscore:                  # trailing underscore
        raise _bad_literal(s, orig_base)

    if not values:
        raise _bad_literal(s, orig_base)

    # Digit-count limit (CPython 3.11): applies to non-power-of-two bases.
    is_power_of_two = (base & (base - 1)) == 0
    if not is_power_of_two and len(values) > _MAX_STR_DIGITS:
        raise ValueError(
            f"Exceeds the limit ({_MAX_STR_DIGITS} digits) for integer string "
            f"conversion: value has {len(values)} digits; use "
            f"sys.set_int_max_str_digits() to increase the limit"
        )

    # Base 0 forbids leading zeros on nonzero literals such as "012".
    if leading_zero and any(values):
        raise _bad_literal(s, orig_base)

    val = 0
    for v in values:
        val = val * base + v

    return -val if neg else val
