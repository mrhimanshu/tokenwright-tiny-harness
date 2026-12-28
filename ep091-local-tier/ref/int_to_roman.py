import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def _to_roman(n):
    out = ""
    for val, sym in [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= val: out += sym; n -= val
    return out

def int_to_roman(n):
    return _to_roman(n)

int_to_roman = int_to_roman
