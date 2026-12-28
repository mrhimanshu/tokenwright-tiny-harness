def flatten(x: list) -> list:
    """Return a flat list of all the ints in x, in left-to-right order.

    x is a list whose items are ints or (arbitrarily nested) lists.
    Uses an explicit stack of iterators, so deep nesting does not hit
    Python's recursion limit.
    """
    result = []
    stack = [iter(x)]
    while stack:
        try:
            item = next(stack[-1])
        except StopIteration:
            stack.pop()
            continue
        if isinstance(item, list):
            stack.append(iter(item))
        else:
            result.append(item)
    return result
