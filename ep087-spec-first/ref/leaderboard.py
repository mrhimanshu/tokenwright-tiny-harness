def leaderboard(submissions, banned=frozenset(), top=10):
    ban = {b.lower() for b in banned}; P = {}
    for name, pts, ts in sorted(submissions, key=lambda x: x[2]):
        if pts < 0 or name.lower() in ban: continue
        p = P.setdefault(name.lower(), dict(name=name, n=0, best=None, bt=None))
        p["n"] += 1
        if p["best"] is None or pts > p["best"]: p["best"], p["bt"] = pts, ts
    rows = sorted((p for p in P.values() if p["n"] >= 3), key=lambda p: (-p["best"], p["bt"]))
    out = []
    for i, p in enumerate(rows):
        rank = out[-1]["rank"] if out and out[-1]["points"] == p["best"] else i + 1
        out.append(dict(rank=rank, player=p["name"], points=p["best"]))
    return out[:top]
