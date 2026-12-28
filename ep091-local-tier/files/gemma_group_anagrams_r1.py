from collections import defaultdict
from typing import List

def group_anagram_words(words: List[str]) -> List[List[str]]:
    """
    Groups words that are anagram of each other (case-sensitive).
    Returns the groups sorted by their first word, with each inner group sorted internally.
    """
    if not words:
        return []

    # Dictionary to map canonical form (sorted tuple of characters) to a list of words
    groups = defaultdict(list)
    for word in words:
        # The canonical form is a tuple of sorted characters
        key = tuple(sorted(word))
        groups[key].append(word)

    # Extract the groups (the lists of words)
    group_list = list(groups.values())

    # Step 1: Sort each individual group internally (as required: "Each group is a sorted list")
    for group in group_list:
        group.sort()

    # Step 2: Sort the list of groups based on the first word of each group
    group_list.sort(key=lambda group: group[0])

    return group_list
