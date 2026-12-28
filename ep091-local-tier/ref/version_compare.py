import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def version_compare(a, b):
    x, y = [int(p) for p in a.split(".")], [int(p) for p in b.split(".")]
    n = max(len(x), len(y)); x += [0] * (n - len(x)); y += [0] * (n - len(y))
    return (x > y) - (x < y)

version_compare = version_compare
