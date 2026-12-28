import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def flatten(x):
    out = []
    for v in x:
        if isinstance(v, list): out.extend(flatten(v))
        else: out.append(v)
    return out

flatten = flatten
