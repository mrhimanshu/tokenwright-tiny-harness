from collections import defaultdict


def group_anagrams(words: list) -> list:
    """Group anagrams together; each group is sorted, and groups are
    sorted by their first word."""
    groups = defaultdict(list)
    for word in words:
        groups[tuple(sorted(word))].append(word)
    return sorted((sorted(group) for group in groups.values()), key=lambda g: g[0])
