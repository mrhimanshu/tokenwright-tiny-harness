import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def group_anagrams(words):
    g = {}
    for w in words: g.setdefault("".join(sorted(w)), []).append(w)
    return sorted(sorted(v) for v in g.values())

group_anagrams = group_anagrams
