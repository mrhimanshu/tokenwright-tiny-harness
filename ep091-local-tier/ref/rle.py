import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def rle(s):
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]: j += 1
        out.append(f"{s[i]}{j - i}"); i = j
    return "".join(out)

rle_encode = rle
