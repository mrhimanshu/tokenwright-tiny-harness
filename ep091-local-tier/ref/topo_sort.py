import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def topo_sort(deps):
    import heapq
    nodes = set(deps)
    for v in deps.values(): nodes |= set(v)
    indeg = {n: 0 for n in nodes}; rev = {n: [] for n in nodes}
    for n, ds in deps.items():
        for d in set(ds): indeg[n] += 1; rev[d].append(n)
    h = [n for n in nodes if indeg[n] == 0]; heapq.heapify(h); out = []
    while h:
        n = heapq.heappop(h); out.append(n)
        for m in rev[n]:
            indeg[m] -= 1
            if indeg[m] == 0: heapq.heappush(h, m)
    if len(out) != len(nodes): raise ValueError("cycle")
    return out

topo_sort = topo_sort
