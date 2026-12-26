"""summary tables for EP089 -> summary.txt + summary.json"""
import json, math, statistics as st, collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "results.jsonl"))]
EARLY, LATE = 0.045, 0.125
def insync(e): return e is not None and -EARLY <= e <= LATE

def baselines(true, fps):
    """errors of two non-AI strategies that only use which frame first shows the contact"""
    snap, mid = [], []
    for e in true:
        k = math.floor(e * fps + 1e-9); prev = k / fps; nxt = (k + 1) / fps
        snap.append(nxt - e); mid.append((prev + nxt) / 2 - e)
    return snap, mid

g = collections.defaultdict(list)
for r in R: g[(r["model"][7:], r["kind"], r["fps"])].append(r)
lines, J = [], {}
models = sorted({k[0] for k in g}, key=lambda m: ["haiku-5-5", "sonnet-5-6", "opus-5-6"].index(m))
kinds = ["ball", "drops", "walk", "hammer2", "lamp"]
fpss = sorted({k[2] for k in g})

def agg(rs):
    ev = sum(len(r["true"]) for r in rs); syn = sum(r["synced"] for r in rs)
    errs = [e for r in rs for e in r["errs"] if e is not None]
    return dict(n=len(rs), events=ev, synced=syn, pct=round(100 * syn / ev, 1) if ev else None, missed=sum(r["missed"] for r in rs), extra=sum(r["extra"] for r in rs),
                med_abs_ms=round(1000 * st.median(abs(e) for e in errs), 1) if errs else None, cost=round(sum(r["cost"] for r in rs), 3))

lines.append("IN SYNC (-45..+125 ms) % of events, by model x fps (all scenes)")
for m in models:
    row = []
    for f in fpss:
        a = agg([r for k, v in g.items() if k[0] == m and k[2] == f for r in v]); J[f"{m}|all|{f}"] = a; row.append(f"{f:>2}fps {a['pct']:5}% ({a['synced']}/{a['events']}, med {a['med_abs_ms']} ms, miss {a['missed']}, extra {a['extra']})")
    lines.append(f"  {m:10s} " + " | ".join(row))
lines.append("")
lines.append("BY SCENE (% in sync, median |error| ms)")
for k in kinds:
    lines.append(f" {k}")
    # baselines
    seen = {}
    for r in R:
        if r["kind"] == k: seen[(r["seed"], r["fps"])] = r["true"]
    for f in fpss:
        snap, mid = [], []
        for (s, ff), tr in seen.items():
            if ff == f: a, b = baselines(tr, f); snap += a; mid += b
        if snap:
            ps = 100 * sum(insync(e) for e in snap) / len(snap); pm = 100 * sum(insync(e) for e in mid) / len(mid)
            J[f"baseline|{k}|{f}"] = dict(snap_pct=round(ps, 1), mid_pct=round(pm, 1), snap_med_ms=round(1000 * st.median(abs(e) for e in snap), 1), mid_med_ms=round(1000 * st.median(abs(e) for e in mid), 1))
            lines.append(f"    {f:>2}fps baseline: snap-to-frame {ps:5.1f}% (med {1000*st.median(abs(e) for e in snap):.0f} ms) | midpoint {pm:5.1f}% (med {1000*st.median(abs(e) for e in mid):.0f} ms)")
        for m in models:
            rs = g.get((m, k, f), [])
            if rs:
                a = agg(rs); J[f"{m}|{k}|{f}"] = a
                lines.append(f"    {f:>2}fps {m:10s} {a['pct']:5}% ({a['synced']}/{a['events']}) med {a['med_abs_ms']} ms miss {a['missed']} extra {a['extra']}")
lines.append("")
tot = agg(R); lines.append(f"total runs {len(R)}, cost ${tot['cost']}")
open(os.path.join(HERE, "summary.txt"), "w").write("\n".join(lines)); json.dump(J, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print("\n".join(lines))
