def roman_to_int(s: str) -> int:
    """
    Converts a valid Roman numeral (I V X L C D M, standard subtractive forms 
    such as IV, IX, XL, XC, CD, CM) between 1 and 3999 to an int.
    """
    roman_map = {
        'I': 1,
        'V': 5,
        'X': 10,
        'L': 50,
        'C': 100,
        'D': 500,
        'M': 1000
    }
    
    total = 0
    n = len(s)
    
    for i in range(n):
        current_value = roman_map[s[i]]
        
        # Check if there is a next character and if the current value is smaller
        # than the next value (indicating subtraction)
        if i < n - 1 and current_value < roman_map[s[i+1]]:
            total -= current_value
        else:
            total += current_value
            
    return total

# Example usage (for testing purposes)
if __name__ == '__main__':
    print(f"'III' -> {roman_to_int('III')}")
    print(f"'MCMXCIV' -> {roman_to_int('MCMXCIV')}")
    print(f"'XL' -> {roman_to_int('XL')}")
    print(f"'IV' -> {roman_to_int('IV')}")
    print(f"'LVIII' -> {roman_to_int('LVIII')}")
    print(f"'VIII' -> {roman_to_int('VIII')}")
    print(f"'MMMCMXCIX' -> {roman_to_int('MMMCMXCIX')}")
