"""summary tables for EP072: python analyse.py [results.jsonl] -> prints + summary.json"""
import json, sys, collections, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from world import make_thread, render, fval, FIELDS, mentions

rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results.jsonl"))]
seen = set(); R = []
AMB = {}
for r in rows:                      # dedupe, first copy wins
    k = (r["model"], r["fmt"], r["n"], r["seed"], r["effort"])
    if k in seen: continue
    seen.add(k)
    if (r["seed"], r["n"]) not in AMB: AMB[(r["seed"], r["n"])] = make_thread(r["seed"], r["n"])["ambiguous"]
    amb = AMB[(r["seed"], r["n"])]
    r["grade_all"] = r["grade"]
    r["grade"] = {f: g for f, g in r["grade"].items() if f not in amb}     # ambiguous-by-construction fields dropped
    r["n_ok"] = sum(g == "ok" for g in r["grade"].values()); r["n_f"] = len(r["grade"])
    R.append(r)
short = lambda m: m.replace("claude-", "").replace("-5-5", "").replace("-5-2", "")
cells = collections.defaultdict(list)
for r in R: cells[(short(r["model"]), r["fmt"], r["n"])].append(r)
out = {"cells": {}, "by_kind": {}, "notes": {}}
print(f"{'cell':26s} {'threads':>7s} {'all8':>6s} {'fields':>9s} {'stale':>5s} {'prop':>4s} {'other':>5s} {'miss':>4s} {'cost':>6s} {'in_tok':>7s} {'out_tok':>7s}")
for k in sorted(cells):
    rs = cells[k]; c = collections.Counter(v for r in rs for v in r["grade"].values())
    all8 = sum(r["n_ok"] == r["n_f"] for r in rs); nf = sum(r["n_f"] for r in rs)
    d = dict(threads=len(rs), all8=all8, fields_ok=c["ok"], fields=nf, stale=c["stale"], proposal=c["proposal"],
             other=c["other"], missing=c["missing"], cost=round(sum(r["cost"] for r in rs), 3),
             in_tok=round(sum(r["in_tok"] for r in rs) / len(rs)), out_tok=round(sum(r["out_tok"] for r in rs) / len(rs)),
             seeds_wrong=sorted(r["seed"] for r in rs if r["n_ok"] < r["n_f"]),
             raw_all8=sum(r["grade_all"] and all(v == "ok" for v in r["grade_all"].values()) for r in rs))
    out["cells"]["/".join(map(str, k))] = d
    print(f"{'/'.join(map(str, k)):26s} {len(rs):7d} {all8:3d}/{len(rs):<2d} {c['ok']:4d}/{nf:<4d} {c['stale']:5d} {c['proposal']:4d} {c['other']:5d} {c['missing']:4d} {d['cost']:6.2f} {d['in_tok']:7d} {d['out_tok']:7d}")

# error rate by the kind of event that set the final value (all models, n=40 clean+full)
print("\nfield errors by the event that last touched the field (n=40):")
bk = collections.defaultdict(lambda: collections.Counter())
for r in R:
    if r["n"] != 40: continue
    m = short(r["model"])
    for f, g in r["grade"].items():
        kind = r["last_kind"][f]
        bk[(m, kind)]["n"] += 1; bk[(m, kind)]["wrong"] += g != "ok"
        bk[("ALL", kind)]["n"] += 1; bk[("ALL", kind)]["wrong"] += g != "ok"
kinds = ["kickoff", "update", "relative", "chain", "revert", "original", "proposal", "accepted", "conditional", "typo"]
models = ["haiku", "sonnet", "opus", "fable", "ALL"]
print(f"{'kind':12s}" + "".join(f"{m:>12s}" for m in models))
for kd in kinds:
    print(f"{kd:12s}" + "".join(f"{bk[(m, kd)]['wrong']:5d}/{bk[(m, kd)]['n']:<6d}" for m in models))
out["by_kind"] = {f"{m}/{kd}": dict(bk[(m, kd)]) for m in models for kd in kinds if bk[(m, kd)]["n"]}

# paired: same seeds clean vs full (haiku n40)
for m in ["haiku", "sonnet", "opus"]:
    a = {r["seed"]: r for r in cells.get((m, "clean", 40), [])}; b = {r["seed"]: r for r in cells.get((m, "full", 40), [])}
    s = sorted(set(a) & set(b))
    if s:
        print(f"\npaired {m} n40 clean vs full on {len(s)} seeds: fields ok {sum(a[x]['n_ok'] for x in s)} vs {sum(b[x]['n_ok'] for x in s)} of {sum(a[x]['n_f'] for x in s)}; all-right threads {sum(a[x]['n_ok']==a[x]['n_f'] for x in s)} vs {sum(b[x]['n_ok']==b[x]['n_f'] for x in s)}")
        out["notes"][f"paired_{m}"] = dict(seeds=s, clean_ok=sum(a[x]['n_ok'] for x in s), full_ok=sum(b[x]['n_ok'] for x in s))

# how loud the stale values are in the Outlook-style format (n=40)
st = []
for seed in range(20):
    th = make_thread(seed, 40); txt = render(th, "full")
    for f in FIELDS:
        fin = txt.count(fval(f, th["final"][f]))
        old = [txt.count(fval(f, v)) for v in th["hist"][f][:-1] if v != th["final"][f]]
        if old: st.append((fin, max(old)))
if st:
    out["notes"]["full_mentions"] = dict(fields=len(st), stale_louder=sum(o > f for f, o in st),
                                         median_final=sorted(f for f, _ in st)[len(st) // 2], median_max_stale=sorted(o for _, o in st)[len(st) // 2])
    print("\nfull format, n40 seeds 0-19:", out["notes"]["full_mentions"])
tot = sum(r["cost"] for r in rows)
out["notes"]["total_cost_incl_dupes"] = round(tot, 2)
print(f"\ntotal cost (all rows incl. dupes) ${tot:.2f}")
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
