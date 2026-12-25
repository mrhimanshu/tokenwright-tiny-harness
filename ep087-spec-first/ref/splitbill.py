from decimal import Decimal, ROUND_HALF_UP
def split_bill(total, people, weights=None, tip_percent=0):
    if not people or len(set(people)) != len(people) or total < 0 or tip_percent < 0: raise ValueError
    w = {p: (weights or {}).get(p, 1) if weights is not None else 1 for p in people}
    W = sum(w.values())
    if W == 0: raise ValueError
    tip = int((Decimal(total) * Decimal(str(tip_percent)) / 100).quantize(Decimal(1), ROUND_HALF_UP))
    T = total + tip
    out = {p: T * w[p] // W if isinstance(w[p], int) else int(T * w[p] / W) for p in people}
    left = T - sum(out.values())
    for p in sorted(people, key=lambda p: (-w[p], people.index(p))):
        if left <= 0: break
        out[p] += 1; left -= 1
    return out
