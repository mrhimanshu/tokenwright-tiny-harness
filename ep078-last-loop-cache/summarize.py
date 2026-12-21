"""results.jsonl -> summary.json / summary.txt (mean over seeds, min-max)."""
import json, sys, os, collections
H = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "results.jsonl")
rows = [json.loads(l) for l in open(src)]
G = collections.defaultdict(list)
for r in rows:
    G[(r["task"], r["arch"], r["loops"], r["n"], r["mode"])].append(r)
S, lines = {}, []
for k in sorted(G, key=lambda k: (k[0], k[1], k[2], k[3] or 0, ["recompute", "perloop", "lastloop", "lastloop_stream"].index(k[4]))):
    rs = G[k]
    acc = [100 * r["acc_all"] for r in rs]; tok = [100 * r["acc_tok"] for r in rs]
    pos = [sum(100 * r["acc_pos"][i] for r in rs) / len(rs) for i in range(len(rs[0]["acc_pos"]))]
    d = dict(acc=round(sum(acc) / len(acc), 2), acc_min=round(min(acc), 2), acc_max=round(max(acc), 2),
             tok=round(sum(tok) / len(tok), 2), pos=[round(x, 2) for x in pos], seeds=sorted(r["seed"] for r in rs),
             kv=rs[0]["kv_floats_per_seq"], agree=round(100 * sum(r.get("agree_with_exact", 1) for r in rs) / len(rs), 2),
             gen_s=round(sum(r["gen_s"] for r in rs) / len(rs), 3), train_s=round(sum(r["train_s"] for r in rs) / len(rs), 1))
    S["|".join(str(x) for x in k)] = d
    lines.append(f"{k[0]:6s} {k[1]:8s} L{k[2]} n{str(k[3]):4s} {k[4]:16s} acc {d['acc']:6.2f} [{d['acc_min']:.1f}-{d['acc_max']:.1f}] tok {d['tok']:6.2f} pos {d['pos']} agree {d['agree']:6.2f} kv {d['kv']:.0f} seeds {d['seeds']}")
json.dump(S, open(os.path.join(H, "summary.json"), "w"), indent=1)
open(os.path.join(H, "summary.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
