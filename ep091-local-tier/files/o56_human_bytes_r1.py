_UNITS = ("KiB", "MiB", "GiB", "TiB", "PiB")


def human_bytes(n: int) -> str:
    """Format a non-negative byte count using binary units.

    Values of 1024 or more are shown with one decimal, rounded half up
    using exact integer arithmetic.
    """
    if n < 0:
        raise ValueError("n must be >= 0")
    if n < 1024:
        return f"{n} B"

    idx = 0
    unit = 1024
    while idx < len(_UNITS) - 1 and n >= unit * 1024:
        unit *= 1024
        idx += 1

    # Number of tenths of a unit, rounded half up exactly.
    tenths = (n * 20 + unit) // (2 * unit)

    if tenths >= 10240 and idx < len(_UNITS) - 1:
        idx += 1
        tenths = 10

    return f"{tenths // 10}.{tenths % 10} {_UNITS[idx]}"
