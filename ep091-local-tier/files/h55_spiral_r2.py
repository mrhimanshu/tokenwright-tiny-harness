def spiral_order(matrix: list) -> list:
    """Return the elements of a rectangular matrix in clockwise spiral order,
    starting at the top-left corner. Handles empty matrices and empty rows."""
    if not matrix or not matrix[0]:
        return []

    result = []
    top, bottom = 0, len(matrix) - 1
    left, right = 0, len(matrix[0]) - 1

    while top <= bottom and left <= right:
        # Traverse top row, left to right
        for c in range(left, right + 1):
            result.append(matrix[top][c])
        top += 1

        # Traverse right column, top to bottom
        for r in range(top, bottom + 1):
            result.append(matrix[r][right])
        right -= 1

        # Traverse bottom row, right to left (if still valid)
        if top <= bottom:
            for c in range(right, left - 1, -1):
                result.append(matrix[bottom][c])
            bottom -= 1

        # Traverse left column, bottom to top (if still valid)
        if left <= right:
            for r in range(bottom, top - 1, -1):
                result.append(matrix[r][left])
            left += 1

    return result
