def wrap_text(text: str, width: int) -> list:
    """Greedy word wrap; words longer than width get their own line, unbroken."""
    lines = []
    current = ""
    for word in text.split():
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines
