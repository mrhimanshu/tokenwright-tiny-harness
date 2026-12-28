import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def glob_match(pattern, name):
    return fnmatch.fnmatchcase(name, pattern)

glob_match = glob_match
