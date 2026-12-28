"""Human-readable byte formatting with exact integer arithmetic."""

_UNITS = ("KiB", "MiB", "GiB", "TiB", "PiB")


def human_bytes(n: int) -> str:
    """Format a non-negative byte count using binary units.

    Values below 1024 are shown as whole bytes. Larger values use the largest
    binary unit (KiB..PiB) with the quotient rounded half-up to one decimal,
    computed exactly with integers. If rounding yields 1024.0 and a larger
    unit exists, "1.0" of the next unit is shown instead.
    """
    if n < 0:
        raise ValueError("n must be >= 0")
    if n < 1024:
        return f"{n} B"

    # Choose the largest unit index k (1 => KiB, ..., 5 => PiB) with n >= 1024**k.
    k = 1
    while k < 5 and n >= 1024 ** (k + 1):
        k += 1

    d = 1024 ** k
    # tenths = round_half_up(10 * n / d) computed exactly:
    # floor(10n/d + 1/2) = floor((20n + d) / (2d))
    tenths = (20 * n + d) // (2 * d)
    whole, frac = divmod(tenths, 10)

    if whole == 1024 and k < 5:
        # Rounding reached 1024.0 of this unit; show 1.0 of the next unit.
        return f"1.0 {_UNITS[k]}"

    return f"{whole}.{frac} {_UNITS[k - 1]}"
