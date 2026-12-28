"""Convert integers to Roman numerals."""

_NUMERALS = (
    (1000, "M"),
    (900, "CM"),
    (500, "D"),
    (400, "CD"),
    (100, "C"),
    (90, "XC"),
    (50, "L"),
    (40, "XL"),
    (10, "X"),
    (9, "IX"),
    (5, "V"),
    (4, "IV"),
    (1, "I"),
)


def int_to_roman(n: int) -> str:
    """Return the Roman numeral for n, where 1 <= n <= 3999.

    Raises ValueError if n is outside the supported range.
    """
    if not 1 <= n <= 3999:
        raise ValueError(f"n must be between 1 and 3999, got {n}")

    parts = []
    for value, symbol in _NUMERALS:
        count, n = divmod(n, value)
        parts.append(symbol * count)
    return "".join(parts)
