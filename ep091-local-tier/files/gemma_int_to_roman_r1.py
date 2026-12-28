def int_to_roman(n: int) -> str:
    """
    Converts an integer (1 <= n <= 3999) to a Roman numeral using standard 
    subtractive forms.
    """
    
    # Mapping of integer values to their Roman symbols, ordered from largest to smallest.
    # This order is crucial for the greedy algorithm to work correctly (e.g., recognizing 900 as 'CM' before 500s).
    mapping = [
        (1000, "M"),
        (900, "CM"),
        (500, "D"),
        (400, "CD"),
        (100, "C"),
        (90, "XC"),
        (50, "L"),
        (40, "XL"),
        (10, "X"),
        (9, "IX"),
        (5, "V"),
        (4, "IV"),
        (1, "I")
    ]
    
    result = []
    for value, symbol in mapping:
        while n >= value:
            result.append(symbol)
            n -= value
            
    return "".join(result)

if __name__ == '__main__':
    # Test cases
    assert int_to_roman(1) == "I"
    assert int_to_roman(4) == "IV"
    assert int_to_roman(9) == "IX"
    assert int_to_roman(10) == "X"
    assert int_to_roman(58) == "LVIII"
    assert int_to_roman(1994) == "MCMXCIV"
    assert int_to_roman(3999) == "MMMCMXCIX"
