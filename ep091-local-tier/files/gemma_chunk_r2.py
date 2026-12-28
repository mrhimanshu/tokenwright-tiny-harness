from typing import List

def chunk(items: List[any], n: int) -> List[List[any]]:
    """
    Split items into consecutive chunks of length n.

    The last chunk may be shorter. n must be >= 1.
    Returns an empty list for an empty input.
    """
    if not items:
        return []
    
    if n <= 0:
        raise ValueError("n must be a positive integer.")
        
    return [items[i:i + n] for i in range(0, len(items), n)]

if __name__ == '__main__':
    # Test cases
    
    # Example 1
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    print(f"Test 1 Passed: chunk([1, 2, 3, 4, 5], 2) -> {chunk([1, 2, 3, 4, 5], 2)}")

    # Example 2 (Empty list)
    assert chunk([], 3) == []
    print(f"Test 2 Passed: chunk([], 3) -> {chunk([], 3)}")

    # Example 3 (Chunk size larger than list)
    assert chunk([1, 2], 5) == [[1, 2]]
    print(f"Test 3 Passed: chunk([1, 2], 5) -> {chunk([1, 2], 5)}")

    # Test case: n = 1
    assert chunk([1, 2, 3], 1) == [[1], [2], [3]]
    print(f"Test 4 Passed: chunk([1, 2, 3], 1) -> {chunk([1, 2, 3], 1)}")

    # Test case: list is exactly divisible by n
    assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]
    print(f"Test 5 Passed: chunk([1, 2, 3, 4], 2) -> {chunk([1, 2, 3, 4], 2)}")
