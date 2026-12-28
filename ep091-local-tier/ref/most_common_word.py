import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def most_common_word(text):
    from collections import Counter
    c = Counter(w.lower() for w in re.findall(r"[A-Za-z]+", text))
    if not c: return ""
    m = max(c.values())
    return min(w for w, v in c.items() if v == m)

most_common_word = most_common_word
