def longest_valid_parentheses(s: str) -> int:
    stack = [-1]  # sentinel: index before the start of the current candidate run
    best = 0
    for i, ch in enumerate(s):
        if ch == "(":
            stack.append(i)
        else:
            stack.pop()
            if not stack:
                # unmatched ')' becomes the new base
                stack.append(i)
            else:
                best = max(best, i - stack[-1])
    return best
