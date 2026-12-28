import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def business_days(start, n, holidays):
    h = set(holidays); d = datetime.date.fromisoformat(start)
    ok = lambda x: x.weekday() < 5 and x.isoformat() not in h
    if n == 0:
        while not ok(d): d += datetime.timedelta(days=1)
        return d.isoformat()
    step = 1 if n > 0 else -1; left = abs(n)
    while left:
        d += datetime.timedelta(days=step)
        if ok(d): left -= 1
    return d.isoformat()

add_business_days = business_days
