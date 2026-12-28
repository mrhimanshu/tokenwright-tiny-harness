def flatten(x: list) -> list:
    """
    Flattens a list containing integers and nested lists into a single flat list 
    of integers, preserving left-to-right order.
    """
    result = []
    for item in x:
        if isinstance(item, list):
            result.extend(flatten(item))
        elif isinstance(item, int):
            result.append(item)
    return result
