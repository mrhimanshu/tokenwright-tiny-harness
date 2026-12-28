def roman_to_int(s: str) -> int:
    """
    Converts a valid Roman numeral string to its integer equivalent.

    :param s: A Roman numeral string (e.g., 'MCMXCIV').
    :return: The integer value (1 to 3999).
    """
    roman_map = {
        'I': 1, 'V': 5, 'X': 10, 'L': 50, 
        'C': 100, 'D': 500, 'M': 1000
    }
    
    total = 0
    n = len(s)
    
    for i in range(n):
        current_val = roman_map[s[i]]
        
        # If the current value is less than the next value, it indicates a subtractive case
        # (e.g., IV = 5 - 1). We subtract the current value from the total.
        if i < n - 1 and current_val < roman_map[s[i+1]]:
            total -= current_val
        # Otherwise, we add the current value to the total (e.g., VI = 5 + 1).
        else:
            total += current_val
            
    return total
