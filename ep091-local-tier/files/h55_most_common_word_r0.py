import re
from collections import Counter


def most_common_word(text: str) -> str:
    """Return the most frequent ASCII-letter word (case-insensitive).

    Ties are broken alphabetically. Returns "" if there are no words.
    """
    words = re.findall(r"[A-Za-z]+", text)
    if not words:
        return ""
    counts = Counter(word.lower() for word in words)
    # Highest count first; among equal counts, smallest word alphabetically.
    best = min(counts, key=lambda w: (-counts[w], w))
    return best
