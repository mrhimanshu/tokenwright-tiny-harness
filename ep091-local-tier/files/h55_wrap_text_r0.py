def wrap_text(text: str, width: int) -> list:
    """Greedy word wrap.

    Words are the results of text.split(). Each line is filled with as many
    words as fit (joined by single spaces) without exceeding `width` characters.
    A word longer than `width` is placed on a line by itself, unbroken.
    Returns a list of lines, or [] if there are no words.
    """
    words = text.split()
    lines = []
    current = []
    current_len = 0  # length of ' '.join(current)

    for word in words:
        if not current:
            current = [word]
            current_len = len(word)
        elif current_len + 1 + len(word) <= width:
            current.append(word)
            current_len += 1 + len(word)
        else:
            lines.append(" ".join(current))
            current = [word]
            current_len = len(word)

    if current:
        lines.append(" ".join(current))

    return lines
