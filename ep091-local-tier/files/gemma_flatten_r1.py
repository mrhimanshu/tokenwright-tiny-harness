from typing import List, Union

# Define the expected type structure for clarity
NestedList = List[Union[int, 'NestedList']]

def flatten(x: NestedList) -> List[int]:
    """
    Flattens a list containing integers and arbitrarily nested lists 
    into a single flat list of integers in left-to-right order.

    Args:
        x: The list to flatten.

    Returns:
        A flat list containing all the integers from the input.
    """
    result = []
    
    for item in x:
        # Check if the item is a list (requires recursion)
        if isinstance(item, list):
            result.extend(flatten(item))
        # Check if the item is an integer (the desired element)
        elif isinstance(item, int):
            result.append(item)
            
    return result

# Example Usage (Optional, for verification)
if __name__ == '__main__':
    # Example 1
    test1 = [1, [2, [3, 4]], 5]
    print(f"Flatten {test1} -> {flatten(test1)}")  # Expected: [1, 2, 3, 4, 5]

    # Example 2
    test2 = []
    print(f"Flatten {test2} -> {flatten(test2)}")  # Expected: []

    # Example 3
    test3 = [[[]], [1]]
    print(f"Flatten {test3} -> {flatten(test3)}")  # Expected: [1]

    # Example 4 (Deep nesting)
    test4 = [1, [2, [3, [4, [5]]], 6], 7]
    print(f"Flatten {test4} -> {flatten(test4)}")  # Expected: [1, 2, 3, 4, 5, 6, 7]
