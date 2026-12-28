import re
from collections import Counter


def most_common_word(text: str) -> str:
    """Return the most frequent ASCII-letter word in lowercase.

    Ties are broken alphabetically; returns "" if there are no words.
    """
    counts = Counter(word.lower() for word in re.findall(r"[a-zA-Z]+", text))
    if not counts:
        return ""
    return min(counts, key=lambda word: (-counts[word], word))
