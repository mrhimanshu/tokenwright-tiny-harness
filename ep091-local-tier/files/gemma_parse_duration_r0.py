import re
from typing import List, Tuple

def parse_duration(s: str) -> int:
    """
    Parse a duration string (e.g., '1h30m') into total seconds.
    The format requires digits followed by unit (d, h, m, s),
    and units must appear in strict order (d then h then m then s).
    
    Raises ValueError for incorrect format, empty strings, or violations
    of the ordering constraint.
    """
    if not s:
        raise ValueError("Duration string cannot be empty.")

    # Unit multipliers for seconds
    units_map = {'d': 86400, 'h': 3600, 'm': 60, 's': 1}
    # Ranks define the strict required order (lower rank must appear before higher rank)
    unit_rank = {'d': 0, 'h': 1, 'm': 2, 's': 3}

    # Regex to find all components: (digits)(unit)
    # This assumes units are always single lowercase letters d, h, m, or s.
    matches: List[Tuple[str, str]] = re.findall(r'(\d+)([dhms])', s)
    
    # 1. Format Validation: Check if the extraction covers the entire string exactly.
    # This catches invalid characters, spaces, signs, or missing units.
    reconstructed_s = "".join(f"{val}{unit}" for val, unit in matches)
    if reconstructed_s != s:
        raise ValueError(f"Invalid duration format: '{s}'")
        
    # 2. Constraint Validation: Check for duplicate units (must appear at most once)
    units_found: List[str] = [unit for value, unit in matches]
    if len(set(units_found)) != len(units_found):
        raise ValueError(f"Unit appears more than once in duration: '{s}'")

    # 3. Constraint Validation: Check the strict ordering (d -> h -> m -> s)
    for i in range(len(units_found) - 1):
        current_unit = units_found[i]
        next_unit = units_found[i+1]
        
        if unit_rank[current_unit] > unit_rank[next_unit]:
            # If the rank decreases, the order is violated (e.g., m followed by h)
            raise ValueError(f"Units must appear in order d, h, m, s. Invalid sequence in '{s}'")

    # Calculate total seconds
    total_seconds = 0
    for value_str, unit in matches:
        value = int(value_str)
        total_seconds += value * units_map[unit]
        
    return total_seconds
