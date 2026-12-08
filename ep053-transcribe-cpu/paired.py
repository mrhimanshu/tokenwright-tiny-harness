import json, collections, jiwer
from transformers import WhisperTokenizer
n = WhisperTokenizer.from_pretrained("openai/whisper-tiny").normalize
R = [json.loads(l) for l in open("results.jsonl")]
D = {(r["model"], r["set"], r["uid"]): r for r in R}
out = {}
for s in ["clean", "other", "snr10", "snr5", "snr0"]:
    uids = sorted({r["uid"] for r in R if r["set"] == s})
    w = t = l = 0; sp = []
    for u in uids:
        a, b = D[("cohere_nano", s, u)], D[("whisper_turbo", s, u)]
        ea = jiwer.process_words(n(a["ref"]), n(a["hyp"])); eb = jiwer.process_words(n(b["ref"]), n(b["hyp"]))
        x = ea.substitutions + ea.deletions + ea.insertions; y = eb.substitutions + eb.deletions + eb.insertions
        w += x < y; l += x > y; t += x == y; sp.append(b["wall"] / a["wall"])
    sp.sort()
    tot = {}
    for m in ["cohere_nano", "whisper_turbo", "whisper_small"]:
        o = jiwer.process_words([n(D[(m, s, u)]["ref"]) for u in uids], [n(D[(m, s, u)]["hyp"]) for u in uids])
        tot[m] = dict(S=o.substitutions, D=o.deletions, I=o.insertions, errors=o.substitutions + o.deletions + o.insertions,
                      words=sum(len(n(D[(m, s, u)]["ref"]).split()) for u in uids), empty=sum(1 for u in uids if not D[(m, s, u)]["hyp"].strip()),
                      perfect=sum(1 for u in uids if jiwer.wer(n(D[(m, s, u)]["ref"]), n(D[(m, s, u)]["hyp"])) == 0))
    out[s] = dict(nano_better=w, ties=t, turbo_better=l, speed_ratio_median=round(sp[len(sp)//2], 2), speed_ratio_min=round(sp[0], 2), speed_ratio_max=round(sp[-1], 2), totals=tot)
    print(s, "nano better", w, "tie", t, "turbo better", l, "| turbo/nano wall median", round(sp[len(sp)//2], 2), "range", round(sp[0], 2), round(sp[-1], 2))
    for m, v in tot.items(): print("   ", m, v)
json.dump(out, open("paired_summary.json", "w"), indent=1)
