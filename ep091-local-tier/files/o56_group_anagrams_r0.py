from collections import defaultdict


def group_anagrams(words: list) -> list:
    """Group anagrams (case-sensitive); groups and their contents are sorted."""
    groups = defaultdict(list)
    # Iterating in sorted order keeps each group sorted, and groups are
    # created in order of their first (smallest) word.
    for word in sorted(words):
        groups["".join(sorted(word))].append(word)
    return list(groups.values())
