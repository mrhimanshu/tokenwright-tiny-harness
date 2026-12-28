import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def lru_hits(capacity, ops):
    from collections import OrderedDict
    c = OrderedDict(); out = []
    for op in ops:
        if op[0] == "get":
            if op[1] in c: c.move_to_end(op[1]); out.append(c[op[1]])
            else: out.append(-1)
        else:
            if capacity == 0: continue
            c[op[1]] = op[2]; c.move_to_end(op[1])
            if len(c) > capacity: c.popitem(last=False)
    return out

lru_hits = lru_hits
