from typing import List, Optional

def second_largest(nums: List[int]) -> Optional[int]:
    """
    Return the second largest distinct value in nums, or None if there are fewer than two distinct values.
    """
    # Convert the list to a set to get unique elements
    distinct_nums = set(nums)
    
    # Check if the number of distinct elements is less than 2
    if len(distinct_nums) < 2:
        return None
    
    # Convert the set back to a list and sort it in descending order
    # This puts the largest element at index 0 and the second largest at index 1
    sorted_distinct = sorted(list(distinct_nums), reverse=True)
    
    # Return the element at index 1
    return sorted_distinct[1]

