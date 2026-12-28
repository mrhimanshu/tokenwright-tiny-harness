def group_anagrams(words: list) -> list:
    """
    Group words that are anagrams of each other (case-sensitive).

    Each group is returned as a sorted list of its words (duplicates kept).
    Groups are sorted by their first word.
    """
    groups = {}
    for word in words:
        key = "".join(sorted(word))
        groups.setdefault(key, []).append(word)

    result = [sorted(group) for group in groups.values()]
    result.sort(key=lambda group: group[0])
    return result
