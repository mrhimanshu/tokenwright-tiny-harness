import re
from collections import Counter

def most_common_word(text: str) -> str:
    """
    Finds the most frequent word in the given text.
    Words are defined as maximal runs of ASCII letters (a-z, A-Z).
    Comparison is case-insensitive. If there is a tie, the alphabetically 
    first word is returned. Returns "" if no words are found.
    """
    # Use regex to find all sequences of letters (case-insensitive)
    # [a-zA-Z]+ matches one or more ASCII letters
    words = re.findall(r'[a-zA-Z]+', text)
    
    if not words:
        return ""

    # Normalize words to lowercase
    lower_words = [word.lower() for word in words]
    
    # Count the frequency of each word
    counts = Counter(lower_words)
    
    # Find the maximum frequency
    max_count = 0
    if counts:
        max_count = max(counts.values())
    
    # Find all words that have the maximum frequency
    tied_words = []
    for word, count in counts.items():
        if count == max_count:
            tied_words.append(word)
            
    # If there is a tie, return the one that comes first alphabetically.
    # Since we are dealing with lowercase words, standard sorting works.
    return sorted(tied_words)[0]

if __name__ == '__main__':
    # Test cases
    assert most_common_word('The cat and the hat.') == 'the'
    assert most_common_word('b a B A c') == 'a'  # 'b' (1), 'a' (3), 'c' (1) -> 'a'
    assert most_common_word('123 !!') == ''
    assert most_common_word('') == ''
    assert most_common_word('a b c') == 'a' # All count 1, alphabetical tiebreaker
    assert most_common_word('z a z a') == 'a' # Both 'z' (2), 'a' (2) -> 'a'
    print("All tests passed!")
