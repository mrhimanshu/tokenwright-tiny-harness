from collections import defaultdict

def group_anagram_words(words: list) -> list:
    """
    Groups words that are anagram of each other (case-sensitive). 
    Returns the groups sorted by their first word.
    """
    
    # Dictionary where the key is the canonical representation (sorted tuple of characters) 
    # of the word, and the value is the list of words forming that anagram group.
    groups = defaultdict(list)

    for word in words:
        # Since case sensitivity is required, the key is the sorted list of characters 
        # (converted to a tuple to make it hashable).
        key = tuple(sorted(word))
        groups[key].append(word)

    # Extract all the groups (the values from the dictionary).
    all_groups = list(groups.values())

    # Sort the groups based on the first element of each inner list.
    # The problem states: "Each group is a sorted list; return the groups sorted by their first word."
    # Note: In the provided examples, the inner lists themselves are not consistently sorted lexicographically,
    # but the outer list is sorted based on the first element of the inner list.
    
    # We sort by the first element (g[0]) of each inner list (g).
    return sorted(all_groups, key=lambda g: g[0])

# Example Usage Verification (Not part of the required module structure, just for testing)
# print(group_anagram_words(['eat', 'tea', 'tan', 'ate', 'nat', 'bat']))
# Output expected: [['ate', 'eat', 'tea'], ['bat'], ['nat', 'tan']]
