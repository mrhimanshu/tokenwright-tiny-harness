from typing import List

def wrap_text(text: str, width: int) -> List[str]:
    """
    Performs greedy word wrap on the given text.

    Words are the results of text.split(). Fill each line with as many words as fit
    (joined by single spaces) without exceeding width characters. A word 
    longer than width goes on a line by itself, unbroken.
    
    :param text: The input string to wrap.
    :param width: The maximum allowed width for a line.
    :return: A list of lines, or an empty list if no words are present.
    """
    if width <= 0:
        # Although constraints suggest width >= 1, handling this defensively.
        return []
        
    words = text.split()
    if not words:
        return []

    result = []
    current_line_words = []
    
    for word in words:
        word_len = len(word)
        
        # Case 1: The word is longer than the allowed width. 
        # It must go on its own line, regardless of the current line state.
        if word_len > width:
            # Finalize the existing line first if it's not empty
            if current_line_words:
                result.append(" ".join(current_line_words))
                current_line_words = []
            
            # Add the long word as its own line
            result.append(word)
            continue

        # Case 2: Word fits on the current line
        if not current_line_words:
            # First word on a new line
            current_line_words.append(word)
        else:
            # Check if adding the word + 1 space exceeds the width
            # Length calculation: current line length + 1 (space) + word length
            current_line_length = len(" ".join(current_line_words))
            
            if current_line_length + 1 + word_len <= width:
                # Fits on the current line
                current_line_words.append(word)
            else:
                # Does not fit. Finalize current line and start a new one.
                result.append(" ".join(current_line_words))
                current_line_words = [word]

    # Append the last line if it contains words
    if current_line_words:
        result.append(" ".join(current_line_words))
        
    return result

if __name__ == '__main__':
    # Test Cases
    
    # Example 1: Standard wrap
    print(f"Test 1: {wrap_text('the quick brown fox', 10)}") 
    # Expected: ['the quick', 'brown fox']

    # Example 2: Long word handling
    print(f"Test 2: {wrap_text('a verylongword b', 4)}") 
    # Expected: ['a', 'verylongword', 'b']

    # Example 3: Empty/Whitespace input
    print(f"Test 3: {wrap_text('   ', 5)}") 
    # Expected: []
    
    # Test 4: Single word fit
    print(f"Test 4: {wrap_text('hello', 5)}") 
    # Expected: ['hello']

    # Test 5: Single word overflow
    print(f"Test 5: {wrap_text('superlongword', 5)}") 
    # Expected: ['superlongword']

    # Test 6: Perfect fit
    print(f"Test 6: {wrap_text('abc def', 7)}") 
    # Expected: ['abc def']
    
    # Test 7: Forced split
    print(f"Test 7: {wrap_text('this is a long test sentence', 10)}")
    # Expected: ['this is', 'a long', 'test', 'sentence']
