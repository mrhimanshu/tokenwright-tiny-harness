def version_compare(a: str, b: str) -> int:
    """
    Compares two version strings made of non-negative integers separated by dots.
    A missing part counts as 0.

    Returns:
        -1 if a < b
         0 if a == b
         1 if a > b
    """
    
    # Split strings and convert parts to integers
    try:
        parts_a = [int(p) for p in a.split('.')]
    except ValueError:
        # Handle cases where parts might not be integers, though examples assume valid input
        parts_a = [] 
        
    try:
        parts_b = [int(p) for p in b.split('.')]
    except ValueError:
        parts_b = []

    len_a = len(parts_a)
    len_b = len(parts_b)
    max_len = max(len_a, len_b)
    
    for i in range(max_len):
        # Retrieve part from a, default to 0 if index exceeds length
        val_a = parts_a[i] if i < len_a else 0
        
        # Retrieve part from b, default to 0 if index exceeds length
        val_b = parts_b[i] if i < len_b else 0
        
        if val_a < val_b:
            return -1
        elif val_a > val_b:
            return 1
            
    return 0
