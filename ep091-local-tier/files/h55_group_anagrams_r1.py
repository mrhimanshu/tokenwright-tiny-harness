from collections import defaultdict


def group_anagrams(words: list) -> list:
    """
    Group words that are anagrams of each other (case-sensitive).

    Each group is a sorted list of its words (duplicates kept), and the
    groups are returned sorted by their first word.
    """
    buckets = defaultdict(list)
    for word in words:
        key = "".join(sorted(word))
        buckets[key].append(word)

    groups = [sorted(group) for group in buckets.values()]
    groups.sort(key=lambda group: group[0])
    return groups
