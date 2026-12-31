"""Pixel test detail: per chain, wrong pixels vs the truth after every round; per round, what Claude changed that it wasn't asked to."""
import json, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "edits_px.json")))
R = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl")) if l.startswith('{"chain": "px:')]
grid = lambda s: s.rstrip("\n").split("\n")
C = collections.defaultdict(list)
for d in R: C[d["chain"]].append(d)
out = {"chains": {}, "groups": {}}
for ch, v in sorted(C.items()):
    v.sort(key=lambda d: d["round"]); prev = grid(P["base"]); curve = []; stray = 0; near = 0; missed = 0; ok_rounds = 0; broke = 0
    for d in v:
        e = grid(P["states"][d["round"] - 1]); a = grid(d["doc"])
        wrong = sum(1 for r in range(32) for c in range(32) if a[r][c] != e[r][c]); curve.append(wrong)
        if not d.get("parse_ok"): broke += 1; continue
        tg = {tuple(t) for t in P["edits"][d["round"] - 1]["targets"]}
        changed = {(r, c) for r in range(32) for c in range(32) if a[r][c] != prev[r][c]}
        st = changed - tg; stray += len(st)
        near += sum(1 for (r, c) in st if any(abs(r - tr) + abs(c - tc) <= 2 for tr, tc in tg))
        if not d.get("edit_ok"): missed += 1
        if d.get("edit_ok") and not st: ok_rounds += 1
        prev = a
    out["chains"][ch] = dict(rounds=len(v), curve=curve, final_wrong=curve[-1], max_wrong=max(curve), stray=stray, stray_near_target=near, missed=missed,
                             clean_rounds=ok_rounds, broken_replies=broke, first_error=next((i + 1 for i, w in enumerate(curve) if w), None))
for ch, c in out["chains"].items():
    g = ch.rsplit("|", 1)[0]; out["groups"].setdefault(g, []).append(c)
for g, cs in out["groups"].items():
    print(f"{g:16s} rounds {[c['rounds'] for c in cs]} final_wrong {[c['final_wrong'] for c in cs]} max {[c['max_wrong'] for c in cs]} clean {[c['clean_rounds'] for c in cs]} missed {[c['missed'] for c in cs]} stray {[c['stray'] for c in cs]} near {[c['stray_near_target'] for c in cs]} broken {[c['broken_replies'] for c in cs]} first_err {[c['first_error'] for c in cs]}")
hist = collections.Counter()
for ch, v in C.items():
    if not ch.startswith("px:h55"): continue
    prev = grid(P["base"])
    for d in sorted(v, key=lambda d: d["round"]):
        if not d.get("parse_ok"): continue
        a = grid(d["doc"]); tg = {tuple(t) for t in P["edits"][d["round"] - 1]["targets"]}
        for r in range(32):
            for c in range(32):
                if a[r][c] != prev[r][c] and (r, c) not in tg: hist[min(max(abs(r - tr), abs(c - tc)) for tr, tc in tg)] += 1
        prev = a
out["hist_h55"] = {"1": hist[1], "2": hist[2], "3+": sum(v for k, v in hist.items() if k >= 3), "total": sum(hist.values())}
print("hist", out["hist_h55"])
json.dump(out, open(os.path.join(HERE, "px_detail.json"), "w"))
