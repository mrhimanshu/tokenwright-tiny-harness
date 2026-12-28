def chunk(items: list, n: int) -> list:
    """
    Splits items into consecutive chunks of length n (the last chunk may be shorter).
    n >= 1.
    Returns a list of lists; [] for an empty input.
    """
    if n < 1:
        # Although the prompt specifies n >= 1, handling non-positive n prevents infinite loops
        # and undefined behavior.
        raise ValueError("Chunk size n must be a positive integer.")

    # Using a list comprehension combined with range stepping is the most concise
    # and efficient way to perform this slicing operation.
    return [items[i:i + n] for i in range(0, len(items), n)]

if __name__ == '__main__':
    # Test cases provided in the prompt
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert chunk([], 3) == []
    assert chunk([1, 2], 5) == [[1, 2]]
    
    # Additional edge cases
    assert chunk([1, 2, 3], 1) == [[1], [2], [3]]
    assert chunk([1, 2, 3], 3) == [[1, 2, 3]]
    assert chunk([1], 10) == [[1]]
    assert chunk([1, 2, 3, 4, 5, 6], 3) == [[1, 2, 3], [4, 5, 6]]
    assert chunk([1], 1) == [[1]]
    print("All tests passed.")
