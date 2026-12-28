import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def second_largest(nums):
    s = sorted(set(nums))
    return s[-2] if len(s) >= 2 else None

second_largest = second_largest
