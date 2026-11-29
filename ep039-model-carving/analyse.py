"""lab/runs/*/eval.json + results/speed.json -> summary.json + results/results.jsonl + analyse.txt"""
import json, os, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
rows, per = [], []
for s in (0, 1, 2):
    e = {}
    for m in ("full", "carved"):
        p = f"{H}/runs/s{s}_{m}/eval.json"
        if os.path.exists(p):
            e[m] = json.load(open(p)); mt = [json.loads(l) for l in open(f"{H}/runs/s{s}_{m}/metrics.jsonl")]
            e[m]["final_val_bpb"] = [r for r in mt if "val/bpb" in r][-1]["val/bpb"]
            e[m]["train_seconds"] = [r for r in mt if "time" in r][-1]["time"]
            e[m]["events"] = [r for r in mt if "event" in r]
            rows.append({k: v for k, v in e[m].items()})
    if len(e) == 2:
        per.append({"seed": s, "full": e["full"]["test_bpb"], "carved": e["carved"]["test_bpb"], "delta": e["carved"]["test_bpb"] - e["full"]["test_bpb"],
                    "kept": e["carved"]["kept"], "flops_ratio": e["carved"]["flops_ratio"], "steps": e["carved"]["steps"],
                    "removed": sorted(set(map(tuple, [[0, k, s2] for k in range(8) for s2 in ("attn", "mlp")])) - set(map(tuple, e["carved"]["kept_units"])))})
with open(f"{H}/results/results.jsonl", "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
sp = json.load(open(f"{H}/results/speed.json")) if os.path.exists(f"{H}/results/speed.json") else []
b1 = [r["speedup"] for r in sp if r["batch"] == 1]; b32 = [r["speedup"] for r in sp if r["batch"] == 32]
S = {"n_pairs": len(per), "per_seed": per,
     "full_test_bpb_mean": st.mean(r["full"] for r in per), "carved_test_bpb_mean": st.mean(r["carved"] for r in per),
     "flops_ratio_mean": st.mean(r["flops_ratio"] for r in per), "kept": [r["kept"] for r in per], "steps": [r["steps"] for r in per],
     "speedup_b1": st.mean(b1) if b1 else 0, "speedup_b32": st.mean(b32) if b32 else 0, "speed_rows": sp}
S["flops_cut_pct"] = round(100 * (1 - S["flops_ratio_mean"]))
S["flops_lo"] = round(100 * (1 - max(r["flops_ratio"] for r in per))); S["flops_hi"] = round(100 * (1 - min(r["flops_ratio"] for r in per)))
S["kept_label"] = "/".join(str(k) for k in sorted(set(S["kept"])))
S["carved_steps_label"] = "~{:,}".format(round(st.mean(S["steps"]), -2))
S.setdefault("note_r4", ""); S.setdefault("note_r6", ""); S.setdefault("f6_chip", "")
old = json.load(open(f"{H}/summary.json")) if os.path.exists(f"{H}/summary.json") else {}
for k, v in old.items():
    if k not in S or (k in ("note_r4", "note_r6", "f6_chip") and v): S[k] = v
json.dump(S, open(f"{H}/summary.json", "w"), indent=1)
txt = [f"pairs {len(per)}"] + [f"seed {r['seed']}: full {r['full']:.4f}  carved {r['carved']:.4f}  delta {r['delta']:+.4f}  kept {r['kept']}/16  flops x{r['flops_ratio']:.3f}  steps {r['steps']}  removed {r['removed']}" for r in per]
txt += [f"mean full {S['full_test_bpb_mean']:.4f} carved {S['carved_test_bpb_mean']:.4f}  flops -{S['flops_cut_pct']}%  speed b1 {S['speedup_b1']:.3f} b32 {S['speedup_b32']:.3f}"]
open(f"{H}/analyse.txt", "w").write("\n".join(txt) + "\n"); print("\n".join(txt))
