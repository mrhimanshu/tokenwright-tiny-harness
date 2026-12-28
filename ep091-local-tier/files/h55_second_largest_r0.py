def second_largest(nums: list) -> int | None:
    """Return the second largest distinct value in nums, or None if there
    are fewer than two distinct values."""
    distinct = set(nums)
    if len(distinct) < 2:
        return None
    distinct.remove(max(distinct))
    return max(distinct)
