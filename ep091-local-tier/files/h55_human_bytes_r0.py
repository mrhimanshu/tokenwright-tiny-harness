def human_bytes(n: int) -> str:
    """Format a non-negative byte count using binary units (B, KiB ... PiB).

    Values at or above 1 KiB are shown with exactly one decimal place,
    rounded half up using exact integer arithmetic (no floating point).
    """
    if n < 1024:
        return f"{n} B"

    units = ["KiB", "MiB", "GiB", "TiB", "PiB"]

    # Largest unit index k (1..5) with 1024**k <= n, capped at PiB.
    k = 1
    while k < len(units) and 1024 ** (k + 1) <= n:
        k += 1

    while True:
        d = 1024 ** k
        # tenths = round_half_up(10 * n / d) = floor((20*n + d) / (2*d))
        tenths = (20 * n + d) // (2 * d)
        whole, frac = divmod(tenths, 10)
        # If rounding reaches 1024 of this unit, move to the next larger unit.
        if whole >= 1024 and k < len(units):
            k += 1
            continue
        return f"{whole}.{frac} {units[k - 1]}"
