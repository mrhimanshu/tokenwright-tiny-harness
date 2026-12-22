"""
parse_int(s, base=10) -- a pure-Python reimplementation of int(s, base)
for str arguments, following CPython 3.11 semantics.

No int(), float(), eval, exec, ast, decimal or fractions are used.
Digit values are computed manually; unicodedata is used only to look up
the decimal value of Unicode decimal digits.
"""

import unicodedata

# CPython 3.11 default limit on decimal digits for non-power-of-two bases.
_MAX_STR_DIGITS = 4300


def _invalid(base, s):
    return ValueError(f"invalid literal for int() with base {base}: {s!r}")


def _normalize(s: str) -> str:
    """
    Map the input to an ASCII-only string the way CPython does:
      * every Unicode whitespace character (str.isspace) becomes ' '
      * every Unicode decimal digit (Nd) becomes the ASCII digit with the same value
      * any other non-ASCII character becomes '?' (which is never valid)
    """
    out = []
    for ch in s:
        if ch.isspace():
            out.append(' ')
            continue
        d = unicodedata.decimal(ch, None)
        if d is not None:
            out.append(chr(ord('0') + d))
        elif ord(ch) < 128:
            out.append(ch)
        else:
            out.append('?')
    return ''.join(out)


def _digit_value(ch: str):
    """Value of an ASCII digit/letter, or None if it is not alphanumeric."""
    if '0' <= ch <= '9':
        return ord(ch) - ord('0')
    if 'a' <= ch <= 'z':
        return ord(ch) - ord('a') + 10
    if 'A' <= ch <= 'Z':
        return ord(ch) - ord('A') + 10
    return None


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() expects a str argument")
    if not isinstance(base, int):
        raise TypeError("'base' must be an integer")
    if base != 0 and not (2 <= base <= 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    # Whitespace and digit normalisation; then strip surrounding spaces.
    body = _normalize(s).strip(' ')

    # Optional sign (at most one).
    negative = False
    if body[:1] in ('+', '-') and body[:1] != '':
        negative = body[0] == '-'
        body = body[1:]

    c0 = body[0:1]
    c1 = body[1:2]

    legacy_zero = False  # base 0, leading '0' without a prefix (e.g. "0123")

    # Base deduction for base 0.
    if base == 0:
        if c0 != '0':
            base = 10
        elif c1 in ('x', 'X'):
            base = 16
        elif c1 in ('o', 'O'):
            base = 8
        elif c1 in ('b', 'B'):
            base = 2
        else:
            base = 10
            legacy_zero = True

    # Consume a base prefix matching the (possibly deduced) base.
    if c0 == '0' and (
        (base == 16 and c1 in ('x', 'X')) or
        (base == 8 and c1 in ('o', 'O')) or
        (base == 2 and c1 in ('b', 'B'))
    ):
        body = body[2:]
        # One underscore is allowed directly after the prefix.
        if body[:1] == '_':
            body = body[1:]

    # Parse digits with single underscores between digits.
    digits = []
    prev_underscore = False
    for ch in body:
        if ch == '_':
            # May not start the digit run, may not be doubled.
            if prev_underscore or not digits:
                raise _invalid(base, s)
            prev_underscore = True
            continue
        v = _digit_value(ch)
        if v is None or v >= base:
            raise _invalid(base, s)
        digits.append(v)
        prev_underscore = False

    # Must have at least one digit and must not end with an underscore.
    if prev_underscore or not digits:
        raise _invalid(base, s)

    # Digit-count limit (CPython 3.11 int_max_str_digits) for non-power-of-two bases.
    is_power_of_two = (base & (base - 1)) == 0
    if not is_power_of_two and len(digits) > _MAX_STR_DIGITS:
        raise ValueError(
            f"Exceeds the limit ({_MAX_STR_DIGITS} digits) for integer string conversion"
        )

    # Convert digits to a value (Horner's method).
    value = 0
    for v in digits:
        value = value * base + v

    # "0123" is invalid under base 0 unless the value is zero.
    if legacy_zero and value != 0:
        raise _invalid(base, s)

    return -value if negative else value
