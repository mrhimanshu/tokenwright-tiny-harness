def second_largest(nums: list) -> int | None:
    """
    Return the second largest DISTINCT value in nums, or None if there are 
    fewer than two distinct values.
    """
    # 1. Get all unique elements
    unique_nums = set(nums)
    
    # 2. Convert back to a list and sort it in descending order
    # Sorting handles the case of multiple unique elements correctly
    sorted_unique_nums = sorted(list(unique_nums), reverse=True)
    
    # 3. Check if there are at least two distinct values
    if len(sorted_unique_nums) < 2:
        return None
    
    # 4. The second largest is at index 1 in the descending list
    return sorted_unique_nums[1]

if __name__ == '__main__':
    # Example 1: Standard case with duplicates
    nums1 = [3, 1, 4, 4]
    result1 = second_largest(nums1)
    print(f"second_largest({nums1}) -> {result1}")
    assert result1 == 3

    # Example 2: Only one distinct value
    nums2 = [5, 5]
    result2 = second_largest(nums2)
    print(f"second_largest({nums2}) -> {result2}")
    assert result2 is None

    # Example 3: Empty list
    nums3 = []
    result3 = second_largest(nums3)
    print(f"second_largest({nums3}) -> {result3}")
    assert result3 is None

    # Example 4: Two distinct values
    nums4 = [10, 5]
    result4 = second_largest(nums4)
    print(f"second_largest({nums4}) -> {result4}")
    assert result4 == 5

    # Example 5: Multiple distinct values, large range
    nums5 = [1, 100, 50, 50, 1]
    result5 = second_largest(nums5)
    print(f"second_largest({nums5}) -> {result5}")
    assert result5 == 50
    
    # Example 6: All negative numbers
    nums6 = [-10, -5, -10]
    result6 = second_largest(nums6)
    print(f"second_largest({nums6}) -> {result6}")
    assert result6 == -10

    # Example 7: Two identical distinct values (should be None if only one unique element)
    nums7 = [1, 1]
    result7 = second_largest(nums7)
    print(f"second_largest({nums7}) -> {result7}")
    assert result7 is None
