def int_to_roman(n: int) -> str:
    """
    Converts an integer n (1 <= n <= 3999) to a Roman numeral.
    Uses standard subtractive forms (IV, IX, XL, XC, CD, CM).
    """
    mapping = [
        (1000, 'M'),
        (900, 'CM'),
        (500, 'D'),
        (400, 'CD'),
        (100, 'C'),
        (90, 'XC'),
        (50, 'L'),
        (40, 'XL'),
        (10, 'X'),
        (9, 'IX'),
        (5, 'V'),
        (4, 'IV'),
        (1, 'I')
    ]

    result = []
    
    for value, symbol in mapping:
        while n >= value:
            result.append(symbol)
            n -= value
            
    return "".join(result)

# Example tests (optional, for verification)
if __name__ == "__main__":
    assert int_to_roman(4) == 'IV'
    assert int_to_roman(9) == 'IX'
    assert int_to_roman(49) == 'XLIX'
    assert int_to_roman(58) == 'LVIII'
    assert int_to_roman(1994) == 'MCMXCIV'
    assert int_to_roman(3999) == 'MMMCMXCIX'
    assert int_to_roman(1) == 'I'
    print("All tests passed!")
