def human_bytes(n: int) -> str:
    """Format a non-negative byte count using binary units.

    Values of 1024 and above are shown with one decimal, rounded half up
    using exact integer arithmetic.
    """
    if n < 0:
        raise ValueError("n must be >= 0")
    if n < 1024:
        return f"{n} B"

    units = ("KiB", "MiB", "GiB", "TiB", "PiB")
    last = len(units) - 1

    idx = 0
    unit = 1024
    while idx < last and n >= unit * 1024:
        unit *= 1024
        idx += 1

    # Number of tenths, rounded half up: floor(10n/unit + 1/2)
    tenths = (20 * n + unit) // (2 * unit)

    if tenths >= 10240 and idx < last:
        idx += 1
        tenths = 10

    return f"{tenths // 10}.{tenths % 10} {units[idx]}"
