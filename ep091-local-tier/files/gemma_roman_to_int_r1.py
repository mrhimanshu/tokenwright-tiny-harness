def roman_to_int(s: str) -> int:
    """
    Converts a valid Roman numeral string (1-3999) to an integer.
    
    This implementation uses a greedy approach: if the current character 
    represents a smaller value than the next character, it is subtracted. 
    Otherwise, it is added.
    """
    roman_map = {
        'I': 1, 'V': 5, 'X': 10, 'L': 50, 
        'C': 100, 'D': 500, 'M': 1000
    }
    
    total = 0
    n = len(s)
    
    for i in range(n):
        current_val = roman_map[s[i]]
        
        # Check if there is a next character and if the current value is smaller
        # than the next value (e.g., I followed by V in 'IV')
        if i + 1 < n and current_val < roman_map[s[i+1]]:
            total -= current_val
        else:
            total += current_val
            
    return total
