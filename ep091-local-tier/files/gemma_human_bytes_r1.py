import math

def human_bytes(n: int) -> str:
    """
    Formats a byte count n >= 0 using the largest appropriate unit (B, KiB, MiB, GiB, TiB, PiB).
    The value is displayed with exactly one decimal place, rounded half up.
    If rounding results in 1024.0 and a larger unit exists, it shows '1.0' of the next unit.
    """
    if n < 0:
        raise ValueError("Input byte count must be non-negative.")

    # Base case: Bytes
    if n < 1024:
        return f"{n} B"

    units = [
        ('KiB', 1024**1),
        ('MiB', 1024**2),
        ('GiB', 1024**3),
        ('TiB', 1024**4),
        ('PiB', 1024**5)
    ]

    def round_half_up(value: float) -> float:
        """Custom half-up rounding function to one decimal place."""
        # We use standard floor division on floats after adding 0.5 * factor
        # This correctly implements half-up behavior for positive numbers.
        return (value * 10 + 0.5) // 1.0 / 10.0

    # Iterate through units from smallest (KiB) to largest (PiB)
    for unit_name, divisor in units:
        v = n / divisor
        
        # 1. Calculate the rounded value
        r = round_half_up(v)

        # 2. Check constraints:
        
        # If rounded value is less than 1.0, we need a larger unit.
        if r < 1.0:
            continue

        # If rounded value is exactly 1024.0, and a larger unit exists, 
        # we must skip this unit and try the next larger unit to show '1.0'.
        # Since we iterate upwards, if the current unit produces 1024.0, 
        # the next unit might produce a smaller value (e.g., 1.0).
        if r >= 1024.0 and unit_name != 'PiB':
            # Skip this unit, the next unit is required.
            continue

        # If r >= 1.0 and r < 1024.0 (or unit_name is PiB), this is the correct unit.
        return f"{r:.1f} {unit_name}"
        
    # Fallback (should be covered by PiB check, but ensures coverage)
    return f"{round_half_up(n/1024**5):.1f} PiB"

