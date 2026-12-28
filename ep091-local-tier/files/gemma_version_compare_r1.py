def version_compare(a: str, b: str) -> int:
    """
    Compares two version strings made of non-negative integers separated by dots.
    
    Returns:
        -1 if a < b
         0 if equal
         1 if a > b
    
    Missing parts in a version string are treated as 0.
    """
    
    # Convert version strings into lists of integers
    a_parts = [int(part) for part in a.split('.')]
    b_parts = [int(part) for part in b.split('.')]

    len_a = len(a_parts)
    len_b = len(b_parts)
    
    max_len = max(len_a, len_b)

    for i in range(max_len):
        # Get the value for a, defaulting to 0 if the part index is out of bounds
        val_a = a_parts[i] if i < len_a else 0
        
        # Get the value for b, defaulting to 0 if the part index is out of bounds
        val_b = b_parts[i] if i < len_b else 0
        
        if val_a < val_b:
            return -1
        elif val_a > val_b:
            return 1
            
    return 0
