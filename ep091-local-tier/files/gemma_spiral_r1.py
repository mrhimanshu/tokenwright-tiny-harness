from typing import List

def spiral_order(matrix: List[List[int]]) -> List[int]:
    """
    Returns the elements of a rectangular matrix in clockwise spiral order,
    starting from the top-left corner.
    """
    # Handle empty or invalid matrices (e.g., [] or [[]])
    if not matrix or not matrix[0]:
        return []

    rows = len(matrix)
    cols = len(matrix[0])
    
    top, bottom = 0, rows - 1
    left, right = 0, cols - 1
    
    result = []
    
    while top <= bottom and left <= right:
        
        # 1. Traverse Right (Top row)
        # We iterate from left boundary to right boundary along the current top row
        for c in range(left, right + 1):
            result.append(matrix[top][c])
        top += 1
        
        # If the top boundary moves past the bottom boundary, we are done
        if top > bottom: break

        # 2. Traverse Down (Right column)
        # We iterate from the new top boundary down to the bottom boundary along the current right column
        for r in range(top, bottom + 1):
            result.append(matrix[r][right])
        right -= 1

        # If the right boundary moves past the left boundary, we are done
        if left > right: break

        # 3. Traverse Left (Bottom row)
        # We must check if top boundary is still below or equal to bottom boundary
        # to ensure this row hasn't been processed by the top traversal
        for c in range(right, left - 1, -1):
            result.append(matrix[bottom][c])
        bottom -= 1
        
        # If the bottom boundary moves past the top boundary, we are done
        if top > bottom: break

        # 4. Traverse Up (Left column)
        # We must check if left boundary is still left of or equal to right boundary
        # to ensure this column hasn't been processed by the right traversal
        for r in range(bottom, top - 1, -1):
            result.append(matrix[r][left])
        left += 1
        
    return result

if __name__ == '__main__':
    # Test cases
    print(f"Test 1: {spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9]])} (Expected: [1, 2, 3, 6, 9, 8, 7, 4, 5])")
    print(f"Test 2: {spiral_order([[1, 2], [3, 4], [5, 6]])} (Expected: [1, 2, 4, 6, 5, 3])")
    print(f"Test 3: {spiral_order([])} (Expected: [])")
    print(f"Test 4: {spiral_order([[1]])} (Expected: [1])")
    print(f"Test 5: {spiral_order([[1, 2, 3, 4]])} (Expected: [1, 2, 3, 4])")
    print(f"Test 6: {spiral_order([[1], [2], [3]])} (Expected: [1, 2, 3])")
    print(f"Test 7: {spiral_order([[], []])} (Expected: [])")
    print(f"Test 8: {spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9, 10]])} (Expected: [1, 2, 3, 6, 10, 9, 8, 7, 4, 5])") # Rectangular test
