import re
from collections import Counter

_WORD_RE = re.compile(r"[A-Za-z]+")


def most_common_word(text: str) -> str:
    """Return the most frequent ASCII-letter word, lowercased.

    Words are maximal runs of [A-Za-z], compared case-insensitively.
    Ties are broken by alphabetical order. Returns "" if there are no words.
    """
    words = [w.lower() for w in _WORD_RE.findall(text)]
    if not words:
        return ""
    counts = Counter(words)
    # Highest count first; among equal counts, alphabetically smallest word.
    return min(counts, key=lambda w: (-counts[w], w))
