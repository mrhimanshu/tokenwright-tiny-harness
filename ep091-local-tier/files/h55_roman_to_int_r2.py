def roman_to_int(s: str) -> int:
    """Convert a valid Roman numeral (1..3999) to an integer."""
    values = {
        'I': 1,
        'V': 5,
        'X': 10,
        'L': 50,
        'C': 100,
        'D': 500,
        'M': 1000,
    }
    total = 0
    n = len(s)
    for i, ch in enumerate(s):
        value = values[ch]
        # Subtractive form: a smaller value before a larger one is subtracted.
        if i + 1 < n and value < values[s[i + 1]]:
            total -= value
        else:
            total += value
    return total
