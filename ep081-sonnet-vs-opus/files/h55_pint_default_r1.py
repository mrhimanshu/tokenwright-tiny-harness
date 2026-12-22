"""
parse_int(s, base=10): a pure-Python reimplementation of CPython 3.11's
int(str, base) parsing rules. It does not call int(), float(), eval, exec,
ast, decimal or fractions. Only unicodedata is used, to look up the decimal
value of non-ASCII digits.
"""

import unicodedata

# CPython 3.11 default sys.int_info / int_max_str_digits limit.
_MAX_STR_DIGITS = 4300


def _normalize(s: str) -> str:
    """
    Mirror CPython's _PyUnicode_TransformDecimalAndSpaceToASCII:
      * any character with str.isspace() True becomes ' '
      * any Unicode decimal digit (Nd with a decimal value) becomes '0'..'9'
      * any other non-ASCII character is rejected (it can never be valid)
    """
    out = []
    for ch in s:
        if ch.isspace():
            out.append(' ')
        elif ch.isascii():
            out.append(ch)
        else:
            d = unicodedata.decimal(ch, None)
            if d is None:
                raise ValueError(_invalid_msg(s, 0))
            out.append(chr(0x30 + d))
    return ''.join(out)


def _digit_value(c: str):
    """Value of an ASCII digit/letter, or None if not alphanumeric."""
    if '0' <= c <= '9':
        return ord(c) - 48
    if 'a' <= c <= 'z':
        return ord(c) - 87
    if 'A' <= c <= 'Z':
        return ord(c) - 55
    return None


def _invalid_msg(s, base):
    return "invalid literal for int() with base %d: %r" % (base, s)


def _digits_to_int(digits, base):
    """
    Convert a list of digit values (most significant first) to an int using
    only arithmetic. Digits are accumulated in small chunks to reduce the
    number of big-integer operations.
    """
    result = 0
    chunk = 8
    for start in range(0, len(digits), chunk):
        part = digits[start:start + chunk]
        acc = 0
        for d in part:
            acc = acc * base + d
        result = result * (base ** len(part)) + acc
    return result


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(base, int):
        raise TypeError("'%s' object cannot be interpreted as an integer"
                        % type(base).__name__)
    if not isinstance(s, str):
        raise TypeError("int() argument must be a string, not '%s'"
                        % type(s).__name__)

    base = int(base) if isinstance(base, bool) else base  # bool -> 0/1
    if base != 0 and (base < 2 or base > 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    t = _normalize(s)
    n = len(t)
    i = 0

    # Leading whitespace (already normalized to ' ').
    while i < n and t[i] == ' ':
        i += 1

    # Optional sign.
    negative = False
    if i < n and t[i] in '+-':
        negative = (t[i] == '-')
        i += 1

    # Base deduction / prefix handling (CPython PyLong_FromString).
    error_if_nonzero = False
    b = base
    if b == 0:
        if t[i:i + 1] != '0':
            b = 10
        elif t[i + 1:i + 2] in ('x', 'X'):
            b = 16
        elif t[i + 1:i + 2] in ('o', 'O'):
            b = 8
        elif t[i + 1:i + 2] in ('b', 'B'):
            b = 2
        else:
            # Old C-style octal: only a zero value is acceptable.
            error_if_nonzero = True
            b = 10

    if i < n and t[i] == '0':
        nxt = t[i + 1:i + 2]
        if ((b == 16 and nxt in ('x', 'X')) or
                (b == 8 and nxt in ('o', 'O')) or
                (b == 2 and nxt in ('b', 'B'))):
            i += 2
            # One underscore is allowed right after the prefix.
            if i < n and t[i] == '_':
                i += 1

    # Digits may not start with an underscore.
    if i < n and t[i] == '_':
        raise ValueError(_invalid_msg(s, base))

    # Scan the digit run, validating underscores.
    values = []
    prev = None
    j = i
    while j < n:
        c = t[j]
        if c == '_':
            if prev == '_':          # only single underscores
                raise ValueError(_invalid_msg(s, base))
        else:
            v = _digit_value(c)
            if v is None or v >= b:
                break
            values.append(v)
        prev = c
        j += 1

    if prev == '_':                  # trailing underscore not allowed
        raise ValueError(_invalid_msg(s, base))
    if not values:                   # no digits at all
        raise ValueError(_invalid_msg(s, base))

    # Only trailing whitespace may follow the digits.
    k = j
    while k < n and t[k] == ' ':
        k += 1
    if k != n:
        raise ValueError(_invalid_msg(s, base))

    # Digit-count limit applies to non-power-of-two bases only.
    is_pow2 = (b & (b - 1)) == 0
    if not is_pow2 and len(values) > _MAX_STR_DIGITS:
        raise ValueError(
            "Exceeds the limit (%d digits) for integer string conversion: "
            "value has %d digits; use sys.set_int_max_str_digits() to "
            "increase the limit" % (_MAX_STR_DIGITS, len(values)))

    value = _digits_to_int(values, b)

    # Base 0 with a leading zero and no prefix: only zero is allowed.
    if error_if_nonzero and value != 0:
        raise ValueError(_invalid_msg(s, base))

    return -value if negative else value
