import re
from collections import Counter

def most_common_word(text: str) -> str:
    """
    Finds the most common word in the text. Words are maximal runs of ASCII letters,
    compared case-insensitively. Ties are broken alphabetically (ascending).
    """
    # 1. Extract all maximal runs of ASCII letters and normalize them to lowercase.
    # The regex '[a-zA-Z]+' extracts all sequences of letters.
    words = re.findall(r'[a-zA-Z]+', text.lower())

    if not words:
        return ""

    # 2. Count the frequency of each word.
    word_counts = Counter(words)

    # 3. Determine the most common word.
    # We need to find the maximum frequency.
    max_freq = 0
    if word_counts:
        max_freq = max(word_counts.values())

    # 4. Collect all words that match the maximum frequency.
    candidates = []
    for word, count in word_counts.items():
        if count == max_freq:
            candidates.append(word)

    # 5. Apply the tie-breaker: return the word that comes first alphabetically.
    # Since the candidates are all lowercase, sorting them lexicographically achieves this.
    candidates.sort()
    
    return candidates[0]
