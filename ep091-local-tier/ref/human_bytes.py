import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def human_bytes(n):
    if n < 1024: return f"{n} B"
    units = ["KiB", "MiB", "GiB", "TiB", "PiB"]
    k = 1
    while k < 5 and n >= 1024 ** (k + 1): k += 1
    def fmt(k):
        u = 1024 ** k
        tenths = (n * 10 * 2 + u) // (2 * u)   # round half up of n*10/u
        return tenths
    t = fmt(k)
    if t >= 10240 and k < 5:
        k += 1; t = fmt(k)
    return f"{t // 10}.{t % 10} {units[k - 1]}"

human_bytes = human_bytes
