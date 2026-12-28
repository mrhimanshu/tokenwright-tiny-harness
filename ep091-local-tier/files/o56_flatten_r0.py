def flatten(x: list) -> list:
    """Return a flat list of all ints in x, in left-to-right order."""
    result = []
    stack = [iter(x)]
    while stack:
        for item in stack[-1]:
            if isinstance(item, list):
                stack.append(iter(item))
                break
            result.append(item)
        else:
            stack.pop()
    return result
