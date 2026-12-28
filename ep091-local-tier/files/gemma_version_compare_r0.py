def version_compare(a: str, b: str) -> int:
    """
    Compares two version strings (e.g., '1.2.10') part by part numerically.
    A missing part counts as 0.

    Returns:
        -1 if a < b
         0 if a == b
         1 if a > b
    """
    
    # Split version strings and convert parts to integers
    parts_a = [int(x) for x in a.split('.')]
    parts_b = [int(x) for x in b.split('.')]

    len_a = len(parts_a)
    len_b = len(parts_b)
    max_len = max(len_a, len_b)

    # Iterate up to the length of the longest version
    for i in range(max_len):
        # Retrieve the i-th part, treating missing parts as 0
        val_a = parts_a[i] if i < len_a else 0
        val_b = parts_b[i] if i < len_b else 0

        if val_a < val_b:
            return -1
        elif val_a > val_b:
            return 1
            
    # If all corresponding parts are equal, the versions are equal
    return 0
