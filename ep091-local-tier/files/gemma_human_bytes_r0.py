import math

def human_bytes(n: int) -> str:
    """
    Format a byte count n >= 0 using binary prefixes (KiB, MiB, GiB, TiB, PiB).
    The value is displayed with exactly one decimal place, rounded half up.
    If rounding results in 1024.0 and a larger unit exists, the unit is promoted 
    and the value is displayed as 1.0 of the next unit.
    """
    if n == 0:
        return "0 B"

    UNITS = ['B', 'KiB', 'MiB', 'GiB', 'TiB', 'PiB']

    def round_half_up(value, precision=1):
        """Rounds a value to the specified precision using the half up rule."""
        factor = 10 ** precision
        # Mathematical rounding: floor(value * factor + 0.5) / factor
        return math.floor(value * factor + 0.5) / factor

    # 1. Find the largest index k such that n / 1024^k >= 1.
    # We search from the highest possible unit down to 'B'.
    k = len(UNITS) - 1
    while k >= 0:
        # Using floating point division here is safe for determining the magnitude.
        if n / (1024 ** k) >= 1:
            break
        k -= 1

    # Special case: Bytes (k=0)
    if k == 0:
        return f"{n} B"

    # 2. Calculate the value V_k for the unit found
    M_k = 1024 ** k
    V_k = n / M_k

    # 3. Apply half up rounding to one decimal place
    V_rounded = round_half_up(V_k, 1)

    # 4. Check promotion condition: if V_rounded is 1024.0 and a larger unit exists, promote.
    if V_rounded == 1024.0 and k + 1 < len(UNITS):
        k += 1
        V_final = 1.0
    else:
        V_final = V_rounded

    return f"{V_final:.1f} {UNITS[k]}"

if __name__ == '__main__':
    # Test cases provided in requirements
    assert human_bytes(1023) == '1023 B'
    assert human_bytes(1536) == '1.5 KiB'
    assert human_bytes(1048575) == '1.0 MiB'
    
    # Edge cases and specific tests
    assert human_bytes(0) == '0 B'
    assert human_bytes(1) == '1 B'
    assert human_bytes(1024) == '1.0 KiB'
    assert human_bytes(2048) == '2.0 KiB'
    assert human_bytes(1537) == '1.5 KiB' # Rounding test 
    
    # Promotion case: 1024^2 - 1 (1048575 bytes -> 1023.999... KiB -> 1024.0 -> 1.0 MiB)
    assert human_bytes(1048575) == '1.0 MiB'
    
    # Case exactly 2 MiB
    assert human_bytes(1048576) == '1.0 MiB'
    
    # Case where rounding is required but does not hit 1024.0
    # 1.5 * 1024 = 1536. 1.6 * 1024 = 1638.4. 
    # Test 1638.4 bytes. Should be 1.6 KiB.
    assert human_bytes(1638) == '1.6 KiB'
