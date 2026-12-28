import re
from collections import Counter
from typing import Dict

def most_common_word(text: str) -> str:
    """
    Finds the most frequent word in the given text.
    Words are defined as maximal runs of ASCII letters.
    Comparison is case-insensitive. Ties are broken alphabetically.
    """
    
    # 1. Extract all maximal runs of ASCII letters.
    words = re.findall(r'[a-zA-Z]+', text)

    if not words:
        return ""

    # 2. Normalize to lowercase and count frequencies.
    # We use a standard dictionary approach to manage counts and handle the iteration for tie-breaking.
    word_counts: Dict[str, int] = {}
    for word in words:
        lower_word = word.lower()
        word_counts[lower_word] = word_counts.get(lower_word, 0) + 1

    # 3. Determine the winner based on frequency (max) and alphabetical order (min).
    
    best_word = ""
    max_count = -1

    for word, count in word_counts.items():
        if count > max_count:
            # Found a new undisputed winner
            max_count = count
            best_word = word
        elif count == max_count:
            # Tie breaker: choose the lexicographically smaller word
            if best_word == "" or word < best_word:
                best_word = word
                
    return best_word
