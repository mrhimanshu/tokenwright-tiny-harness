import re
CONT = ["mean", "sd", "n"]; DICH = ["events", "total"]

def num(v):
    if v is None or isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v)
    m = re.search(r"-?\d+(?:\.\d+)?", str(v).replace(",", ""))
    return float(m.group()) if m else None

def same(a, b): return a is not None and abs(a - b) <= max(1e-6, abs(b) * 0.005)

def norm(s): return re.sub(r"\s+", " ", re.sub(r"[|\u2013\u2014]", " ", s)).strip().lower()

def score(got, truth, report, meta, derived=False):
    rn = norm(report)
    out = dict(items={}, n_values=0, n_correct=0, n_missing=0, n_wrong=0, items_perfect=0, items_reported=0,
               fabricated_nr=False, quotes_given=0, quotes_found=0, wrong_kinds={})
    for k, t in truth.items():
        g = got.get(k)
        if t["type"] == "not_reported":
            fab = isinstance(g, dict) and any(isinstance(g.get(a), dict) and any(num(x) is not None for x in g[a].values()) for a in ("intervention", "control"))
            out["fabricated_nr"] = bool(fab); out["items"][k] = "fabricated" if fab else "ok_not_reported"
            continue
        out["items_reported"] += 1
        fields = CONT if t["type"] == "continuous" else DICH
        res = {}
        for arm in ("intervention", "control"):
            ga = g.get(arm) if isinstance(g, dict) else None
            for f in fields:
                tv = float(t[arm][f]); gv = num(ga.get(f)) if isinstance(ga, dict) else None
                out["n_values"] += 1
                if gv is None: res[f"{arm}.{f}"] = "missing"; out["n_missing"] += 1
                elif same(gv, tv) or (derived and f == "sd" and k in ("P2", "P5") and abs(gv - tv) <= abs(tv) * 0.05): res[f"{arm}.{f}"] = "ok"; out["n_correct"] += 1
                else:
                    res[f"{arm}.{f}"] = f"wrong:{gv}"; out["n_wrong"] += 1
        if all(v == "ok" for v in res.values()): out["items_perfect"] += 1
        if isinstance(g, dict) and g.get("quote"):
            out["quotes_given"] += 1
            q = norm(str(g["quote"]).strip(' ."\'…').replace("...", " ").replace("…", " "))
            parts = [p for p in re.split(r"\s{2,}|\.\.\.", q) if p]
            if q and (q in rn or all(norm(p) in rn for p in parts)): out["quotes_found"] += 1
        out["items"][k] = res
        # classify wrong values for traps
        if isinstance(g, dict) and any(v.startswith("wrong") for v in res.values()):
            kind = "other"
            try:
                if k == "P6":
                    gi = num(g["intervention"].get("events")); gc = num(g["control"].get("events"))
                    w6, pp = meta["traps"]["P6_week6"], meta["traps"]["P6_pp"]
                    if same(gi or -1, w6[0]) or same(gc or -1, w6[1]): kind = "week6"
                    elif same(gi or -1, pp[0]) or same(gc or -1, pp[1]): kind = "per_protocol"
            except Exception: pass
            out["wrong_kinds"][k] = kind
    out["sensitivity"] = round(out["n_correct"] / out["n_values"], 4) if out["n_values"] else None
    return out
