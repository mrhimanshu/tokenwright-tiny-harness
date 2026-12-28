import re
from collections import Counter


def most_common_word(text: str) -> str:
    """Return the most frequent ASCII-letter word (case-insensitive).

    Words are maximal runs of ASCII letters. The result is lowercase.
    Ties are broken alphabetically. Returns "" if there are no words.
    """
    words = [w.lower() for w in re.findall(r"[A-Za-z]+", text)]
    if not words:
        return ""
    counts = Counter(words)
    # Highest count first; among equal counts, alphabetically smallest.
    return min(counts, key=lambda w: (-counts[w], w))
