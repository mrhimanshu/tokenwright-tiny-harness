def flatten(x: list) -> list:
    """
    Flattens a nested list containing integers into a single list of integers 
    in left-to-right order.
    """
    result = []
    for item in x:
        if isinstance(item, int):
            result.append(item)
        elif isinstance(item, list):
            # Recurse on the sublist and extend the result
            result.extend(flatten(item))
    return result
