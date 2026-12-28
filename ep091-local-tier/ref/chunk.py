import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def chunk(items, n):
    return [items[i:i + n] for i in range(0, len(items), n)]

chunk = chunk
