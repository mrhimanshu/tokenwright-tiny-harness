from typing import List

def merge_intervals(intervals: List[List[int]]) -> List[List[int]]:
    """
    Merges overlapping or touching intervals in a list of [start, end] pairs.

    Args:
        intervals: A list of intervals, each represented as [start, end].

    Returns:
        A list of merged intervals, sorted by start time.
    """
    if not intervals:
        return []

    # Sort the intervals based on their start time. 
    # This is essential for the greedy approach to work efficiently.
    sorted_intervals = sorted(intervals, key=lambda x: x[0])

    merged = []
    
    for interval in sorted_intervals:
        # If the list of merged intervals is empty, or if the current interval
        # does not overlap with the last merged interval, append it.
        if not merged or interval[0] > merged[-1][1]:
            merged.append(interval)
        else:
            # If there is an overlap or they touch, merge the current interval
            # with the last interval in the result.
            merged[-1][1] = max(merged[-1][1], interval[1])
            
    return merged
