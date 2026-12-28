def merge_intervals(intervals: list) -> list:
    if not intervals:
        return []

    # Sort by start, then by end, so overlapping/touching runs are contiguous.
    ordered = sorted((int(s), int(e)) for s, e in intervals)

    merged = []
    cur_start, cur_end = ordered[0]
    for start, end in ordered[1:]:
        # Touching (start == cur_end) or overlapping (start < cur_end) merges.
        if start <= cur_end:
            if end > cur_end:
                cur_end = end
        else:
            merged.append([cur_start, cur_end])
            cur_start, cur_end = start, end
    merged.append([cur_start, cur_end])
    return merged
