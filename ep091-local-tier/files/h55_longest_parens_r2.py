def longest_valid_parentheses(s: str) -> int:
    """
    Return the length of the longest contiguous substring of s that is a
    valid (well-formed) parentheses string. s contains only '(' and ')'.
    """
    best = 0
    stack = [-1]  # sentinel: index before the start of the current candidate
    for i, ch in enumerate(s):
        if ch == '(':
            stack.append(i)
        else:
            stack.pop()
            if not stack:
                # Unmatched ')' at index i; it becomes the new sentinel.
                stack.append(i)
            else:
                best = max(best, i - stack[-1])
    return best
