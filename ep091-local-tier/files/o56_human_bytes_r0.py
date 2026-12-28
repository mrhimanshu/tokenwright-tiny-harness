def human_bytes(n: int) -> str:
    """Format a byte count using binary units, rounding half up exactly."""
    if n < 1024:
        return f"{n} B"

    units = ("KiB", "MiB", "GiB", "TiB", "PiB")
    last = len(units) - 1

    # Find the largest unit such that n / unit >= 1 (capped at PiB).
    idx = 0
    size = 1024
    while idx < last and n >= size * 1024:
        size *= 1024
        idx += 1

    # Value in tenths, rounded half up with exact integer arithmetic.
    tenths = (n * 20 + size) // (2 * size)

    # Rounding reached 1024.0: promote to the next unit if there is one.
    if tenths >= 10240 and idx < last:
        idx += 1
        tenths = 10

    return f"{tenths // 10}.{tenths % 10} {units[idx]}"
