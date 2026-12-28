def int_to_roman(n: int) -> str:
    """
    Converts an integer (1 <= n <= 3999) to its Roman numeral representation
    using standard subtractive forms (IV, IX, XL, XC, CD, CM).
    """
    # Define the mapping of values to symbols, ordered from largest to smallest.
    # Crucially, subtractive forms (e.g., 900/CM, 400/CD) are included
    # to allow for a greedy conversion process.
    mapping = [
        (1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'),
        (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'),
        (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')
    ]

    result = []
    
    for value, symbol in mapping:
        # Greedily subtract the largest possible value from n
        while n >= value:
            result.append(symbol)
            n -= value
            
    return "".join(result)

if __name__ == '__main__':
    # Test cases provided in the problem description
    assert int_to_roman(4) == 'IV'
    assert int_to_roman(1994) == 'MCMXCIV'
    assert int_to_roman(3999) == 'MMMCMXCIX'
    
    # Additional edge cases
    assert int_to_roman(1) == 'I'
    assert int_to_roman(58) == 'LVIII'
    assert int_to_roman(5) == 'V'
    assert int_to_roman(100) == 'C'
    assert int_to_roman(3999) == 'MMMCMXCIX'
    print("All tests passed.")
