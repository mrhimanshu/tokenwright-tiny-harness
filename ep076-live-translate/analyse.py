import json, sys, collections, statistics as st
R = [json.loads(l) for l in open("results.jsonl")]
from score import score
for r in R: r.update(score(r["item"], r["back"], r["lang"]))
models = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
from items import LANGS
for m in models:
    rs = [r for r in R if r["model"] == m]
    if not rs: continue
    bad = [r for r in rs if not r["ok"]]
    print(f"\n== {m}: {len(bad)}/{len(rs)} failed checks, leaks {sum(r['leak'] for r in rs)}, median fwd {st.median(r['fwd_secs'] for r in rs):.2f}s, "
          f"fwd $ {sum(r['fwd_cost'] for r in rs):.3f}, back $ {sum(r['back_cost'] for r in rs):.3f}, median out tok {st.median(r['fwd_out_tok'] for r in rs)}")
    print("  by lang:", {L: f"{sum(not r['ok'] for r in rs if r['lang']==L)}/{sum(1 for r in rs if r['lang']==L)}" for L in LANGS})
    c = collections.Counter((r["item"], r["lang"]) for r in bad)
    for (i, L), n in c.most_common():
        tot = sum(1 for r in rs if r["item"] == i and r["lang"] == L)
        ex = next(r for r in bad if r["item"] == i and r["lang"] == L)
        print(f"  {i} {L:8s} {n}/{tot} | {ex['back'][:160]!r}")
    for r in rs:
        if r["leak"]: print("  LEAK", r["item"], r["lang"], repr(r["fwd"][:160]))

# script check on the forward text (first 40 letters)
import re
SCRIPT = {"Hindi": r"[ऀ-ॿ]", "Japanese": r"[぀-ヿ一-鿿]", "Arabic": r"[؀-ۿ]", "Tamil": r"[஀-௿]", "Amharic": r"[ሀ-፿]"}
print("\n== wrong script at the start of the output")
for m in models:
    rs = [r for r in R if r["model"] == m and r["lang"] in SCRIPT]
    w = []
    for r in rs:
        letters = [ch for ch in r["fwd"] if ch.isalpha()][:20]
        good = sum(bool(re.match(SCRIPT[r["lang"]], ch)) for ch in letters)
        if letters and good < len(letters) / 2: w.append(r)
    print(m, f"{len(w)}/{len(rs)}", [(r["item"], r["lang"], r["fwd"][:30]) for r in w])
