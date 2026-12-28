def spiral_order(matrix: list) -> list:
    """Return the elements of a rectangular matrix in clockwise spiral order,
    starting at the top-left corner.

    Handles empty matrices and matrices whose rows are empty.
    """
    if not matrix or not matrix[0]:
        return []

    result = []
    top, bottom = 0, len(matrix) - 1
    left, right = 0, len(matrix[0]) - 1

    while top <= bottom and left <= right:
        # Top row, left to right
        for j in range(left, right + 1):
            result.append(matrix[top][j])
        top += 1

        # Right column, top to bottom
        for i in range(top, bottom + 1):
            result.append(matrix[i][right])
        right -= 1

        # Bottom row, right to left (only if a row remains)
        if top <= bottom:
            for j in range(right, left - 1, -1):
                result.append(matrix[bottom][j])
            bottom -= 1

        # Left column, bottom to top (only if a column remains)
        if left <= right:
            for i in range(bottom, top - 1, -1):
                result.append(matrix[i][left])
            left += 1

    return result
