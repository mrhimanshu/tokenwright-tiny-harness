from typing import List

def wrap_text(text: str, width: int) -> List[str]:
    """
    Performs greedy word wrap on the given text to fit within a specified width.

    Words are the results of text.split(). Lines are filled greedily until the
    next word does not fit. A word longer than width goes on a line by itself.

    Args:
        text: The input string to wrap.
        width: The maximum character width allowed per line (width >= 1).

    Returns:
        A list of strings, where each string is a line of wrapped text,
        or an empty list if the input contains no words.
    """
    # Use split() to automatically handle arbitrary whitespace and filter out empty strings
    words = text.split()

    if not words:
        return []

    lines: List[str] = []
    current_line = ""

    for word in words:
        if not current_line:
            # Start the first line or a new line
            current_line = word
        else:
            # Check if the word fits on the current line (including the space)
            # Length required = current_line_length + 1 (space) + word_length
            potential_length = len(current_line) + 1 + len(word)

            if potential_length <= width:
                # Word fits, append it
                current_line += " " + word
            else:
                # Word does not fit, finalize the current line
                lines.append(current_line)
                # Start a new line with the current word
                current_line = word
                
    # Append the last line collected
    if current_line:
        lines.append(current_line)

    return lines

# Example Usage Verification (Optional, but good practice)
if __name__ == '__main__':
    # Example 1: Standard wrap
    result1 = wrap_text('the quick brown fox', 10)
    print(f"'{wrap_text('the quick brown fox', 10)}'")  # Expected: ['the quick', 'brown fox']

    # Example 2: Long word handling
    result2 = wrap_text('a verylongword b', 4)
    print(f"'{wrap_text('a verylongword b', 4)}'")  # Expected: ['a', 'verylongword', 'b']

    # Example 3: Empty or whitespace only
    result3 = wrap_text('   ', 5)
    print(f"'{wrap_text('   ', 5)}'")  # Expected: []

    # Example 4: Single word longer than width
    result4 = wrap_text('supercalifragilistic', 5)
    print(f"'{wrap_text('supercalifragilistic', 5)}'") # Expected: ['supercalifragilistic']

    # Example 5: Perfect fit
    result5 = wrap_text('one two three', 12)
    print(f"'{wrap_text('one two three', 12)}'") # Expected: ['one two three']
    
    # Example 6: Minimal width (1)
    result6 = wrap_text('abc def', 1)
    print(f"'{wrap_text('abc def', 1)}'") # Expected: ['a', 'b', 'c', 'd', 'e', 'f']
