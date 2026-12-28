import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def merge_intervals(intervals):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out

merge_intervals = merge_intervals
