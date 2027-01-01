"""fast domain-propagation solver for the zebra puzzles (counts solutions up to limit)"""
def solve(n, cats, vals, clues, limit=2):
    keys = [(c, v) for c in cats for v in vals[c]]
    D0 = {k: set(range(n)) for k in keys}
    for cl in clues:
        if cl[0] == "pos": D0[(cl[1], cl[2])] &= {cl[3]}
        elif cl[0] == "notpos": D0[(cl[1], cl[2])].discard(cl[3])
    bin_ = [cl for cl in clues if cl[0] not in ("pos", "notpos")]
    REL = {"same": lambda a, b: a == b, "diff": lambda a, b: a != b, "leftof": lambda a, b: a + 1 == b,
           "next": lambda a, b: abs(a - b) == 1, "before": lambda a, b: a < b}
    def prop(D):
        changed = True
        while changed:
            changed = False
            for t, c1, v1, c2, v2 in bin_:
                A, B = D[(c1, v1)], D[(c2, v2)]; f = REL[t]
                nA = {a for a in A if any(f(a, b) for b in B)}; nB = {b for b in B if any(f(a, b) for a in nA)}
                if nA != A or nB != B:
                    D[(c1, v1)], D[(c2, v2)] = nA, nB; changed = True
                    if not nA or not nB: return False
            for c in cats:
                for v in vals[c]:
                    if len(D[(c, v)]) == 1:
                        h = next(iter(D[(c, v)]))
                        for w in vals[c]:
                            if w != v and h in D[(c, w)]:
                                D[(c, w)] = D[(c, w)] - {h}; changed = True
                                if not D[(c, w)]: return False
                for h in range(n):
                    hs = [v for v in vals[c] if h in D[(c, v)]]
                    if not hs: return False
                    if len(hs) == 1 and len(D[(c, hs[0])]) > 1: D[(c, hs[0])] = {h}; changed = True
        return True
    count = 0
    def rec(D):
        nonlocal count
        if count >= limit or not prop(D): return
        open_ = [k for k in keys if len(D[k]) > 1]
        if not open_: count += 1; return
        k = min(open_, key=lambda k: len(D[k]))
        for h in sorted(D[k]):
            E = {x: set(y) for x, y in D.items()}; E[k] = {h}; rec(E)
            if count >= limit: return
    rec({k: set(v) for k, v in D0.items()})
    return count
