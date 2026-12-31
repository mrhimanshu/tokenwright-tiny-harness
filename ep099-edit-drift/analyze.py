"""results.jsonl -> summary.json + DATA.md tables. Pixel diff (ImageMagick) for any round whose file isn't byte-identical to the truth."""
import json, collections, subprocess, os, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
TRUTH = {"": json.load(open(os.path.join(HERE, "edits.json")))["states"], "big:": json.load(open(os.path.join(HERE, "edits_big.json")))["states"]}
def pixdiff(a, b):
    with tempfile.TemporaryDirectory() as d:
        pa, pb = os.path.join(d, "a.svg"), os.path.join(d, "b.svg"); open(pa, "w").write(a); open(pb, "w").write(b)
        r = subprocess.run(["compare", "-metric", "AE", "-fuzz", "6%", pa, pb, os.path.join(d, "x.png")], capture_output=True, text=True)
        try: return int(float(r.stderr.split()[0]))
        except Exception: return -1
G = collections.defaultdict(list)
for d in R: G[(d["chain"].split("|")[0], d["arm"])].append(d)
S = {"groups": {}, "total_cost": round(sum(d["cost"] for d in R), 2), "n_edits": len(R)}
for (fm, arm), v in sorted(G.items()):
    chains = sorted({d["chain"] for d in v}); file = "big" if fm.startswith("big:") else "px" if fm.startswith("px:") else "small"
    bad = [d for d in v if not (d.get("parse_ok") and d.get("edit_ok") and d.get("n_collateral") == 0 and d.get("byte_identical"))]
    px = []
    for d in bad:
        if file == "px": px.append(d.get("n_collateral") or 0)
        elif d.get("parse_ok"): px.append(pixdiff(d["doc"], TRUTH["big:" if file == "big" else ""][d["round"] - 1]))
    full = [c for c in chains if sum(1 for d in v if d["chain"] == c) == 100]
    final_ok = sum(1 for c in full if [d for d in v if d["chain"] == c][-1].get("byte_identical"))
    S["groups"][f"{fm}|{arm}"] = dict(file=file, model=fm.split(":")[-1], arm=arm, chains=len(chains), full_chains=len(full), edits=len(v),
        edit_ok=sum(1 for d in v if d.get("edit_ok")), parse_fail=sum(1 for d in v if not d.get("parse_ok")),
        collateral_rounds=sum(1 for d in v if (d.get("n_collateral") or 0) > 0), collateral_values=sum(d.get("n_collateral") or 0 for d in v),
        byte_identical=sum(1 for d in v if d.get("byte_identical")), final_identical=final_ok,
        cost=round(sum(d["cost"] for d in v), 3), out_tokens=sum(d["out"] for d in v), mean_out=round(sum(d["out"] for d in v) / len(v)),
        mean_secs=round(sum(d["secs"] for d in v) / len(v), 2), max_pixels_off=max(px) if px else 0,
        bad=[dict(chain=d["chain"], round=d["round"], ins=d["instruction"], coll=d.get("collateral"), edit_ok=d.get("edit_ok"), err=d.get("err"), byte=d.get("byte_identical")) for d in bad][:40])
json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
for k, g in S["groups"].items():
    print(f"{k:22s} chains {g['chains']} edits {g['edits']:4d} ok {g['edit_ok']:4d} coll_rounds {g['collateral_rounds']:3d} vals {g['collateral_values']:3d} byte {g['byte_identical']:4d} final {g['final_identical']}/{g['full_chains']} parsefail {g['parse_fail']} px {g['max_pixels_off']} cost {g['cost']} out {g['mean_out']} s {g['mean_secs']}")
print("total", S["total_cost"], S["n_edits"])
