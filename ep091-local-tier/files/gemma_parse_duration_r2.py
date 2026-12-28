import re

def parse_duration(s: str) -> int:
    """
    Parses a duration string (e.g., "1h30m") into total seconds.

    The format requires units (d, h, m, s) to appear in order, each at most once.
    """
    if not s:
        raise ValueError("Empty duration string provided")

    # Define units, values, and required order
    UNIT_MAP = {
        'd': 86400,
        'h': 3600,
        'm': 60,
        's': 1
    }
    ORDER = ['d', 'h', 'm', 's']

    # 1. Tokenization: Find all (number, unit) pairs
    # The regex captures the digits and the single unit character
    matches = re.findall(r'(\d+)([dhms])', s)

    # 2. Validation: Ensure the entire string is composed of valid tokens
    # We reconstruct the string from the matched tokens and compare it to the input
    reconstructed_s = "".join([f"{val}{unit}" for val, unit in matches])
    if reconstructed_s != s:
        raise ValueError("Duration string contains invalid characters or structure")

    total_seconds = 0
    
    # Keep track of units used and the index of the last unit used in the required ORDER
    seen_units = []
    last_order_index = -1

    # 3. Sequence and Uniqueness Validation & Calculation
    for value_str, unit in matches:
        
        # Check for uniqueness (each unit type used at most once)
        if unit in seen_units:
            raise ValueError(f"Unit '{unit}' used multiple times.")

        # Get the required order index for this unit
        try:
            current_order_index = ORDER.index(unit)
        except ValueError:
            # Should not happen given the regex, but good practice
            raise ValueError(f"Unknown unit encountered: {unit}")

        # Check for sequential order (must appear later than the previously seen unit)
        if current_order_index < last_order_index:
            raise ValueError("Units must appear in order: d, h, m, s.")

        # If the unit is valid and adheres to sequence/uniqueness, calculate its value
        value = int(value_str)
        seconds = value * UNIT_MAP[unit]
        total_seconds += seconds
        
        seen_units.append(unit)
        last_order_index = current_order_index

    return total_seconds

