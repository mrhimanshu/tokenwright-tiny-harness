from typing import List

def spiral_order(matrix: List[List[int]]) -> List[int]:
    """
    Returns the elements of a rectangular matrix in clockwise spiral order.
    """
    if not matrix or not matrix[0]:
        return []

    rows = len(matrix)
    cols = len(matrix[0])
    
    result = []
    
    # Boundaries
    top, bottom = 0, rows - 1
    left, right = 0, cols - 1

    while top <= bottom and left <= right:
        
        # 1. Traverse Right (Top row)
        for c in range(left, right + 1):
            result.append(matrix[top][c])
        top += 1

        # 2. Traverse Down (Right column)
        for r in range(top, bottom + 1):
            result.append(matrix[r][right])
        right -= 1

        # Check if remaining rows exist to avoid double processing
        if top <= bottom:
            # 3. Traverse Left (Bottom row)
            for c in range(right, left - 1, -1):
                result.append(matrix[bottom][c])
            bottom -= 1

        # Check if remaining columns exist to avoid double processing
        if left <= right:
            # 4. Traverse Up (Left column)
            for r in range(bottom, top - 1, -1):
                result.append(matrix[r][left])
            left += 1
            
    return result
