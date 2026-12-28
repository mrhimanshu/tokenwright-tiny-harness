import math

def human_bytes(n: int) -> str:
    """
    Formats a byte count n >= 0 using standard byte units (B, KiB, MiB, etc.).
    Uses half-up rounding to one decimal place and handles overflow by moving 
    to the next unit.
    """
    if n < 0:
        raise ValueError("Input must be non-negative.")
    if n < 1024:
        return f"{n} B"

    UNITS = [
        (1024, "KiB"),
        (1024**2, "MiB"),
        (1024**3, "GiB"),
        (1024**4, "TiB"),
        (1024**5, "PiB"),
    ]
    
    def custom_round(value: float) -> float:
        """
        Rounds a float to one decimal place using half-up rule.
        (e.g., 1.15 rounds to 1.2)
        """
        # Multiply by 10, add 0.5 for half-up, truncate (int), and divide by 10.0
        return int(value * 10 + 0.5) / 10.0

    idx = 0
    
    # Loop through units until the value, when rounded, is less than 1024.0
    while idx < len(UNITS):
        divisor, unit_name = UNITS[idx]
        value = n / divisor
        
        rounded_value = custom_round(value)
        
        # Check if the rounded value reaches 1024.0 or greater.
        if rounded_value >= 1024.0:
            # If at the maximum defined unit (PiB) and overflow occurs, stop here.
            if idx == len(UNITS) - 1:
                return f"{rounded_value:.1f} {unit_name}"
            
            # Otherwise, move to the next larger unit
            idx += 1
            continue
        else:
            # This is the correct unit. Format to exactly one decimal place.
            return f"{rounded_value:.1f} {unit_name}"
            
    # This path should be unreachable given the PiB unit covers everything larger than 1024.
    return ""
