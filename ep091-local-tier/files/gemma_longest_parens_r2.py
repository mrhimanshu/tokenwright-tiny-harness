def longest_valid_parentheses(s: str) -> int:
    """
    Find the length of the longest contiguous substring that is a valid 
    (well-formed) parentheses string.
    """
    max_length = 0
    # Stack stores indices. Initialize with -1 to handle the base case 
    # where the valid substring starts at index 0.
    stack = [-1]

    for i, char in enumerate(s):
        if char == '(':
            # Push the index of the open parenthesis
            stack.append(i)
        else:  # char == ')'
            # Pop the last element (index of the matching '(' or previous delimiter)
            stack.pop()

            if not stack:
                # If the stack becomes empty, it means the current ')' is unmatched
                # relative to the current sequence. Push the current index as 
                # the new potential starting point/delimiter.
                stack.append(i)
            else:
                # The current top of the stack is the index immediately preceding 
                # the start of the current valid sequence.
                current_length = i - stack[-1]
                if current_length > max_length:
                    max_length = current_length
    
    return max_length
