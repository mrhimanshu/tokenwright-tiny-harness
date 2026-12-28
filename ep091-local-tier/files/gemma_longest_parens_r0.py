from typing import List

def longest_valid_parentheses(s: str) -> int:
    """
    Finds the length of the longest contiguous substring of 's' that is a valid 
    (well-formed) parentheses string.

    Args:
        s: A string containing only "(" and ")".

    Returns:
        The length of the longest valid parentheses substring.
    """
    max_length = 0
    stack: List[int] = [-1]  # Stack stores indices. Initialize with -1 to handle base cases.

    for i, char in enumerate(s):
        if char == '(':
            # Push the current index onto the stack
            stack.append(i)
        else:  # char == ')'
            # Pop the top element of the stack
            stack.pop()
            
            if not stack:
                # If the stack is empty, it means the current ')' doesn't have a matching 
                # opening bracket within the current valid sequence. We push the 
                # current index as the new baseline for future calculations.
                stack.append(i)
            else:
                # If the stack is not empty, the current ')' matches the index
                # at the top of the stack. The length of the current valid substring
                # is i - stack[-1] (current index minus the index of the 
                # element *before* the start of the current valid sequence).
                current_length = i - stack[-1]
                if current_length > max_length:
                    max_length = current_length
                    
    return max_length

if __name__ == '__main__':
    assert longest_valid_parentheses('(()') == 2
    assert longest_valid_parentheses(')()())') == 4
    assert longest_valid_parentheses('') == 0
    assert longest_valid_parentheses('()') == 2
    assert longest_valid_parentheses('()()()') == 6
    assert longest_valid_parentheses('((()))') == 6
    assert longest_valid_parentheses('((()))()') == 8
