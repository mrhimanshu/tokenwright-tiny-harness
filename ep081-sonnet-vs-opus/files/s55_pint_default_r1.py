import sys
import unicodedata


def _digit_value(c):
    if '0' <= c <= '9':
        return ord(c) - 48
    if 'a' <= c <= 'z':
        return ord(c) - 87
    if 'A' <= c <= 'Z':
        return ord(c) - 55
    return None


def _convert(vals, base):
    # Divide-and-conquer conversion of a list of digit values.
    def conv(lo, hi):
        if hi - lo <= 24:
            r = 0
            for k in range(lo, hi):
                r = r * base + vals[k]
            return r
        mid = (lo + hi) // 2
        return conv(lo, mid) * (base ** (hi - mid)) + conv(mid, hi)
    return conv(0, len(vals))


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() requires a str")
    try:
        import operator
        base = operator.index(base)
    except TypeError:
        raise TypeError("base must be an integer")
    if base != 0 and (base < 2 or base > 36):
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    # Mimic _PyUnicode_TransformDecimalAndSpaceToASCII
    t = []
    for ch in s:
        if ch.isspace():
            t.append(' ')
        else:
            d = unicodedata.decimal(ch, None)
            if d is not None:
                t.append(chr(48 + d))
            elif ord(ch) < 127:
                t.append(ch)
            else:
                t.append('?')
    n = len(t)

    def at(j):
        return t[j] if j < n else ''

    i = 0
    while i < n and t[i] == ' ':
        i += 1
    sign = 1
    if at(i) == '+':
        i += 1
    elif at(i) == '-':
        i += 1
        sign = -1

    error_if_nonzero = False
    if base == 0:
        if at(i) != '0':
            base = 10
        else:
            c = at(i + 1)
            if c in ('x', 'X'):
                base = 16
            elif c in ('o', 'O'):
                base = 8
            elif c in ('b', 'B'):
                base = 2
            else:
                base = 8
                error_if_nonzero = True

    if at(i) == '0':
        c = at(i + 1)
        if ((base == 16 and c in ('x', 'X')) or
                (base == 8 and c in ('o', 'O')) or
                (base == 2 and c in ('b', 'B'))):
            i += 2
            if at(i) == '_':
                i += 1

    if at(i) == '_':
        raise ValueError("invalid literal for int()")

    vals = []
    prev = ''
    j = i
    while j < n:
        c = t[j]
        if c == '_':
            if prev == '_':
                raise ValueError("invalid literal for int()")
        else:
            v = _digit_value(c)
            if v is None or v >= base:
                break
            vals.append(v)
        prev = c
        j += 1
    if prev == '_':
        raise ValueError("invalid literal for int()")
    if not vals:
        raise ValueError("invalid literal for int()")
    while j < n and t[j] == ' ':
        j += 1
    if j != n:
        raise ValueError("invalid literal for int()")

    is_binary_base = (base & (base - 1)) == 0
    if not is_binary_base:
        getter = getattr(sys, "get_int_max_str_digits", None)
        limit = getter() if getter is not None else 4300
        if limit > 0 and len(vals) > 640 and len(vals) > limit:
            raise ValueError("Exceeds the limit (%d digits) for integer string conversion" % limit)

    result = _convert(vals, base)
    if error_if_nonzero and result != 0:
        raise ValueError("invalid literal for int() with base 0")
    return sign * result
