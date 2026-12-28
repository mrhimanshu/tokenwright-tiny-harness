def longest_valid_parentheses(s: str) -> int:
    """
    Find the length of the longest contiguous substring that is a valid 
    (well-formed) parentheses string.
    Time Complexity: O(N)
    Space Complexity: O(1)
    """
    max_len = 0
    n = len(s)
    
    # --- First Pass: Left to Right ---
    # Checks for cases like '()()', ensuring we don't have excess closing brackets
    open_count = 0
    closed_count = 0
    for i in range(n):
        if s[i] == '(':
            open_count += 1
        else:
            closed_count += 1
        
        if open_count == closed_count:
            # Found a balanced substring
            current_length = 2 * open_count
            if current_length > max_len:
                max_len = current_length
        elif closed_count > open_count:
            # Cannot be balanced starting from the current point, reset counts
            open_count = 0
            closed_count = 0
            
    # --- Second Pass: Right to Left ---
    # Checks for cases like '((()))', ensuring we don't have excess opening brackets
    open_count = 0
    closed_count = 0
    for i in range(n - 1, -1, -1):
        char = s[i]
        if char == ')':
            closed_count += 1
        else:
            open_count += 1
            
        if open_count == closed_count:
            # Found a balanced substring
            current_length = 2 * open_count
            if current_length > max_len:
                max_len = current_length
        elif open_count > closed_count:
            # Cannot be balanced ending at the current point, reset counts
            open_count = 0
            closed_count = 0
            
    return max_len
