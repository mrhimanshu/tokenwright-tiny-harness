import json, sys, collections, statistics as st
import jiwer
from transformers import WhisperTokenizer
norm = WhisperTokenizer.from_pretrained("openai/whisper-tiny").normalize  # Whisper English normalizer (both sides)
f = sys.argv[1] if len(sys.argv) > 1 else "results.jsonl"
R = [json.loads(l) for l in open(f)]
g = collections.defaultdict(list)
for r in R: g[(r["model"], r["set"])].append(r)
out = {}
SETS = ["clean", "other", "snr10", "snr5", "snr0"]
models = sorted({r["model"] for r in R})
print(f"{'model':15s} {'set':6s} n  WER%   RTFx(sum)  RTFx(median)  wall_s")
for m in models:
    for s in SETS:
        rs = g.get((m, s));
        if not rs: continue
        refs = [norm(r["ref"]) for r in rs]; hyps = [norm(r["hyp"]) for r in rs]
        o = jiwer.process_words(refs, hyps)
        wer = 100 * o.wer
        dur = sum(r["dur"] for r in rs); wall = sum(r["wall"] for r in rs)
        rtf = st.median(r["dur"] / r["wall"] for r in rs)
        per = [100 * jiwer.wer(a, b) for a, b in zip(refs, hyps)]
        out[f"{m}|{s}"] = dict(n=len(rs), wer=round(wer, 2), sub=o.substitutions, dele=o.deletions, ins=o.insertions, words=sum(len(x.split()) for x in refs),
                               rtfx_total=round(dur / wall, 2), rtfx_median=round(rtf, 2), audio_s=round(dur, 1), wall_s=round(wall, 1),
                               perfect=sum(1 for p in per if p == 0), worst=round(max(per), 1))
        print(f"{m:15s} {s:6s} {len(rs):2d} {wer:6.2f} {dur/wall:8.2f} {rtf:10.2f} {wall:9.1f}")
json.dump(out, open(f.replace(".jsonl", "_summary.json"), "w"), indent=1)
