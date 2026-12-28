import re

def parse_duration(s: str) -> int:
    """
    Parses a duration string (e.g., "1h30m") into total seconds.
    Units supported: d (86400), h (3600), m (60), s (1).
    Units must appear in order (d, h, m, s) and each at most once.
    """
    if not s:
        raise ValueError("Empty duration string provided")

    UNITS = {
        'd': 86400,
        'h': 3600,
        'm': 60,
        's': 1
    }
    expected_order = ['d', 'h', 'm', 's']

    # Regex to capture numeric value (\d+) followed by a unit character ([dhmms]).
    # This handles the structural requirement of (digits followed by unit).
    matches = list(re.finditer(r'(\d+)([dhmms])', s))

    # Check if the regex successfully reconstructed the entire original string
    # (i.e., ensures no extra characters or invalid formats exist).
    reconstructed_s = "".join(f"{m.group(1)}{m.group(2)}" for m in matches)
    if reconstructed_s != s:
        raise ValueError(f"Invalid duration format or unrecognized characters in '{s}'")

    parsed_parts = []
    
    # Check order and uniqueness constraints simultaneously
    seen_units = set()
    
    for m in matches:
        value = int(m.group(1))
        unit = m.group(2)

        # Constraint check 1: Unit must appear at most once
        if unit in seen_units:
            raise ValueError(f"Unit '{unit}' appears multiple times.")

        # Constraint check 2: Units must appear in the specified order (d, h, m, s)
        if seen_units:
            # Check the index of the last unit seen against the current unit
            last_seen_unit = sorted(list(seen_units))[-1]
            last_idx = expected_order.index(last_seen_unit)
            current_idx = expected_order.index(unit)
            
            if current_idx < last_idx:
                raise ValueError("Units must appear in the specified order (d, h, m, s).")
        
        parsed_parts.append((value, unit))
        seen_units.add(unit)

    # Calculate total seconds
    total_seconds = 0
    for value, unit in parsed_parts:
        total_seconds += value * UNITS[unit]
        
    return total_seconds
