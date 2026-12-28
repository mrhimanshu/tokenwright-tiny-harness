"""Human-readable byte formatting with exact, integer-only half-up rounding."""

_UNITS = ("KiB", "MiB", "GiB", "TiB", "PiB")


def _tenths(n: int, k: int) -> int:
    """Return round_half_up(n / 1024**k * 10) computed exactly with integers.

    k is the unit exponent (1 for KiB, ..., 5 for PiB).
    """
    d = 1024 ** k
    q, r = divmod(n * 10, d)
    if 2 * r >= d:  # remainder >= half => round half up
        q += 1
    return q


def human_bytes(n: int) -> str:
    if n < 0:
        raise ValueError("n must be >= 0")
    if n < 1024:
        return f"{n} B"

    # Largest unit exponent k (1..5) such that n >= 1024**k, capped at PiB.
    k = 1
    while k < 5 and n >= 1024 ** (k + 1):
        k += 1

    t = _tenths(n, k)

    # Rounding reached 1024.0 of this unit: show 1.0 of the next unit instead.
    if t >= 10240 and k < 5:
        k += 1
        t = _tenths(n, k)

    return f"{t // 10}.{t % 10} {_UNITS[k - 1]}"
