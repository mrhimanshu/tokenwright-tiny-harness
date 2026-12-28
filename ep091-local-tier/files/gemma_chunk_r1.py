from typing import List

def chunk(items: List, n: int) -> List[List]:
    """
    Split items into consecutive chunks of length n (the last chunk may be shorter).
    n >= 1.
    Return a list of lists; [] for an empty input.
    """
    if not items:
        return []
    
    if n <= 0:
        raise ValueError("Chunk size n must be positive.")

    return [items[i:i + n] for i in range(0, len(items), n)]

if __name__ == '__main__':
    # Test cases
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert chunk([], 3) == []
    assert chunk([1, 2], 5) == [[1, 2]]
    assert chunk([1, 2, 3], 1) == [[1], [2], [3]]
    assert chunk([1], 1) == [[1]]
    assert chunk([1, 2, 3, 4], 4) == [[1, 2, 3, 4]]
    
    # Edge case: n is a multiple of len(items)
    assert chunk([1, 2], 2) == [[1, 2]]

    print("All test cases passed.")
