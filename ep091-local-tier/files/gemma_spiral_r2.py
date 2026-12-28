from typing import List

def spiral_order(matrix: List[List]) -> List:
    """
    Returns the elements of a rectangular matrix in clockwise spiral order, 
    starting at the top-left corner.
    """
    if not matrix:
        return []
    
    R = len(matrix)
    # Handle potential empty rows or matrices like [[]]
    C = len(matrix[0]) if R > 0 and matrix[0] else 0
    
    if C == 0:
        return []
        
    result = []
    
    # Define boundaries
    top, bottom = 0, R - 1
    left, right = 0, C - 1
    
    while top <= bottom and left <= right:
        
        # 1. Traverse Right (Top row)
        for c in range(left, right + 1):
            result.append(matrix[top][c])
        top += 1
        
        if top > bottom: break
        
        # 2. Traverse Down (Right column)
        for r in range(top, bottom + 1):
            result.append(matrix[r][right])
        right -= 1
        
        if left > right: break
        
        # 3. Traverse Left (Bottom row)
        # Iterate backward from right to left
        for c in range(right, left - 1, -1):
            result.append(matrix[bottom][c])
        bottom -= 1
        
        if top > bottom: break
        
        # 4. Traverse Up (Left column)
        # Iterate backward from bottom to top
        for r in range(bottom, top - 1, -1):
            result.append(matrix[r][left])
        left += 1
        
    return result
