from typing import List

def group_anagram_words(words: List[str]) -> List[List[str]]:
    """
    Groups words that are anagram of each other.

    Args:
        words: A list of strings.

    Returns:
        A list of lists, where each inner list contains words that are anagram 
        of each other. The resulting groups are sorted by their first word.
    """
    
    # Dictionary to store groups: Key = canonical sorted string, Value = list of words
    groups = {}

    for word in words:
        # Generate the canonical key by sorting the characters of the word
        # Example: 'eat' -> sorted -> ['a', 'e', 't'] -> key 'aet'
        key = "".join(sorted(word))
        
        if key not in groups:
            groups[key] = []
        
        groups[key].append(word)
    
    # Extract the values (the lists of anagram groups)
    result = list(groups.values())
    
    # Sort the resulting groups based on the lexicographical order of the first word 
    # in each group.
    result.sort(key=lambda group: group[0])
    
    return result

# Example Tests (Internal check)
if __name__ == '__main__':
    print("Test 1:", group_anagram_words(['eat', 'tea', 'tan', 'ate', 'nat', 'bat']))
    # Expected: [['ate', 'eat', 'tea'], ['bat'], ['nat', 'tan']] (Sorted by 'ate', 'bat', 'nat')
    
    print("Test 2 (Empty):", group_anagram_words([]))
    # Expected: []
    
    print("Test 3 (Duplicates):", group_anagram_words(['a', 'a']))
    # Expected: [['a', 'a']]

    print("Test 4 (Case sensitivity):", group_anagram_words(['A', 'a']))
    # Expected: [['A'], ['a']] (Different keys)
    
    print("Test 5 (Complex sorting):", group_anagram_words(['abc', 'bca', 'z', 'az', 'za']))
    # Groups: 'abc', 'bca' (key 'abc'), 'z' (key 'z'), 'az', 'za' (key 'az')
    # First words: 'abc', 'z', 'az'. Sorted: 'abc', 'az', 'z'
    # Expected: [['abc', 'bca'], ['az', 'za'], ['z']]
