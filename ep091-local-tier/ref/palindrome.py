import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def palindrome(s):
    t = [c.lower() for c in s if c.isalnum()]
    return t == t[::-1]

is_palindrome = palindrome
