def longest_valid_parentheses(s: str) -> int:
    best = 0
    # Stack of indices; -1 is a sentinel marking the position before the current run.
    stack = [-1]
    for i, ch in enumerate(s):
        if ch == "(":
            stack.append(i)
        else:
            stack.pop()
            if not stack:
                # Unmatched ')': becomes the new sentinel.
                stack.append(i)
            else:
                best = max(best, i - stack[-1])
    return best
