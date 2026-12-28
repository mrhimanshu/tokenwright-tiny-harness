def wrap_text(text: str, width: int) -> list:
    """
    Performs greedy word wrapping on the given text to fit a specified width.

    Words are the results of text.split(). Lines are filled greedily 
    without exceeding the width. Words longer than the width go on a line 
    by themselves, unbroken.
    """
    words = text.split()
    if not words:
        return []

    lines = []
    current_line = []

    for word in words:
        word_len = len(word)

        # Handle words that are longer than the specified width
        if word_len > width:
            # If there is an existing partial line, finalize it first
            if current_line:
                lines.append(" ".join(current_line))
                current_line = []
            
            # This long word goes on a line by itself, regardless of width violation
            lines.append(word)
            continue

        # Determine if the word fits on the current line
        # Length calculation: 
        # If current_line is empty: potential_len = word_len
        # If current_line exists: potential_len = current_line_length + 1 (space) + word_len
        
        potential_len = word_len
        if current_line:
            # Current line length = sum of word lengths + number of spaces (which is len(current_line) - 1 if > 0)
            # Since we use " ".join(), the length of current_line is sum(len(w)) + len(current_line) - 1
            
            # Simpler approach for comparison:
            # Calculate length if added: (length of current line joined) + 1 + word_len
            current_line_str = " ".join(current_line)
            potential_len = len(current_line_str) + 1 + word_len
        
        
        if potential_len <= width:
            # The word fits, add it to the current line
            current_line.append(word)
        else:
            # The word does not fit, finalize the current line and start a new one
            if current_line:
                lines.append(" ".join(current_line))
            
            # Start a new line with the current word
            current_line = [word]

    # After processing all words, append any remaining words in the current line
    if current_line:
        lines.append(" ".join(current_line))

    return lines
