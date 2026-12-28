def flatten(x: list) -> list:
    """Return a flat list of all ints in x, in left-to-right order.

    x may contain ints or lists nested to any depth. Uses an explicit
    stack instead of recursion so very deep nesting does not hit the
    recursion limit.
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
