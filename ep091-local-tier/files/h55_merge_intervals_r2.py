def merge_intervals(intervals: list) -> list:
    """
    Merge all intervals that overlap or touch.

    Args:
        intervals: list of [start, end] pairs of ints (start <= end), any order.

    Returns:
        List of [start, end] lists, sorted by start, with overlapping or
        touching intervals merged.
    """
    if not intervals:
        return []

    # Sort copies by start (don't mutate the caller's data).
    ordered = sorted((int(s), int(e)) for s, e in intervals)

    merged = []
    cur_start, cur_end = ordered[0]
    for start, end in ordered[1:]:
        if start <= cur_end:  # overlaps or touches
            if end > cur_end:
                cur_end = end
        else:
            merged.append([cur_start, cur_end])
            cur_start, cur_end = start, end
    merged.append([cur_start, cur_end])

    return merged
