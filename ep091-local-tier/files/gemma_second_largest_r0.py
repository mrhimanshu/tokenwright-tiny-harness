from typing import List, Optional

def second_largest(nums: List[int]) -> Optional[int]:
    """
    Return the second largest DISTINCT value in nums, or None if there are 
    fewer than two distinct values.
    """
    # 1. Get the distinct elements and convert to a sorted list in descending order.
    # Using set() handles the distinct requirement.
    distinct_nums = list(set(nums))
    distinct_nums.sort(reverse=True)
    
    # 2. Check if there are at least two distinct elements.
    if len(distinct_nums) < 2:
        return None
    
    # 3. The second largest distinct value is the element at index 1
    return distinct_nums[1]
