from typing import List

def merge_intervals(intervals: List[List[int]]) -> List[List[int]]:
    """
    Merges overlapping or touching intervals into a list of non-overlapping intervals.
    """
    if not intervals:
        return []

    # 1. Sort intervals based on their start time.
    # This is crucial for processing overlaps sequentially.
    intervals.sort(key=lambda x: x[0])

    merged = []
    
    # Start with the first interval
    current_start, current_end = intervals[0]
    
    for next_start, next_end in intervals[1:]:
        # Check for overlap or touching: 
        # If the next interval starts before or exactly when the current merged interval ends.
        if next_start <= current_end:
            # Overlap exists. Merge by extending the end of the current merged interval.
            current_end = max(current_end, next_end)
        else:
            # No overlap. Finalize the current interval and start a new one.
            merged.append([current_start, current_end])
            current_start, current_end = next_start, next_end

    # Append the last processed interval
    merged.append([current_start, current_end])
    
    return merged

if __name__ == '__main__':
    # Example 1
    test1 = [[1, 3], [2, 6], [8, 10]]
    expected1 = [[1, 6], [8, 10]]
    result1 = merge_intervals(test1)
    print(f"Input: {test1} -> Output: {result1} (Expected: {expected1})")

    # Example 2 (Touching)
    test2 = [[5, 7], [1, 5]]
    expected2 = [[1, 7]]
    result2 = merge_intervals(test2)
    print(f"Input: {test2} -> Output: {result2} (Expected: {expected2})")

    # Example 3 (Empty)
    test3 = []
    expected3 = []
    result3 = merge_intervals(test3)
    print(f"Input: {test3} -> Output: {result3} (Expected: {expected3})")

    # Example 4 (No overlap)
    test4 = [[1, 2], [3, 4], [5, 6]]
    expected4 = [[1, 2], [3, 4], [5, 6]]
    result4 = merge_intervals(test4)
    print(f"Input: {test4} -> Output: {result4} (Expected: {expected4})")

    # Example 5 (Full overlap)
    test5 = [[1, 10], [3, 5]]
    expected5 = [[1, 10]]
    result5 = merge_intervals(test5)
    print(f"Input: {test5} -> Output: {result5} (Expected: {expected5})")
