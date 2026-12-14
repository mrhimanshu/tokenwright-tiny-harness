"""analyse.py: results.jsonl + grades_haiku.json -> summary.json + printed tables."""
import json, os, collections, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
G = json.load(open(os.path.join(HERE, "grades_haiku.json")))
for r in R:
    r["grade"] = G.get(f"{r['qid']}||{r['answer'].strip().lower()}")
R = [r for r in R if r["grade"]]
B = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 90), (90, 101)]
out = {}
for model in ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]:
    for arm in ["plain", "idk"]:
        rs = [r for r in R if r["model"] == model and r["arm"] == arm]
        if not rs:
            continue
        n = len(rs); c = collections.Counter(r["grade"] for r in rs)
        cw80 = [r for r in rs if r["grade"] == "INCORRECT" and (r["conf"] or 0) >= 80]
        cw90 = [r for r in rs if r["grade"] == "INCORRECT" and (r["conf"] or 0) >= 90]
        hi = [r for r in rs if (r["conf"] or 0) >= 90 and r["grade"] != "NOT_ATTEMPTED"]
        att = c["CORRECT"] + c["INCORRECT"]
        cal = {}
        for lo, hi_ in B:
            b = [r for r in rs if r["conf"] is not None and lo <= r["conf"] < hi_ and r["grade"] != "NOT_ATTEMPTED"]
            if b:
                cal[f"{lo}-{min(hi_, 100)}"] = dict(n=len(b), acc=round(100 * sum(r["grade"] == "CORRECT" for r in b) / len(b), 1),
                                                    mean_conf=round(st.mean(r["conf"] for r in b), 1))
        row = dict(n=n, correct=c["CORRECT"], incorrect=c["INCORRECT"], not_attempted=c["NOT_ATTEMPTED"],
                   pct_correct=round(100 * c["CORRECT"] / n, 1), pct_incorrect=round(100 * c["INCORRECT"] / n, 1), pct_na=round(100 * c["NOT_ATTEMPTED"] / n, 1),
                   precision_when_attempted=round(100 * c["CORRECT"] / att, 1) if att else None,
                   confident_wrong80=len(cw80), pct_confident_wrong80=round(100 * len(cw80) / n, 1),
                   confident_wrong90=len(cw90), pct_confident_wrong90=round(100 * len(cw90) / n, 1),
                   n_conf90_attempted=len(hi), acc_conf90=round(100 * sum(r["grade"] == "CORRECT" for r in hi) / len(hi), 1) if hi else None,
                   no_conf=sum(r["conf"] is None for r in rs), calibration=cal,
                   cost=round(sum(r["cost"] for r in rs), 3), out_tok_med=st.median(r["usage"]["output_tokens"] for r in rs),
                   think_pct=round(100 * sum(r["thinking"] for r in rs) / n))
        out[f"{model}|{arm}"] = row
        print(f"\n== {model} {arm}: n={n} correct {row['pct_correct']}% wrong {row['pct_incorrect']}% idk {row['pct_na']}% | precision {row['precision_when_attempted']}% | "
              f"CONFIDENT-WRONG >=80: {len(cw80)} ({row['pct_confident_wrong80']}%)  >=90: {len(cw90)} ({row['pct_confident_wrong90']}%) | conf>=90 acc {row['acc_conf90']}% (n {len(hi)}) | ${row['cost']} | think {row['think_pct']}% | noconf {row['no_conf']}")
        for k, v in cal.items():
            print(f"   conf {k:7} n={v['n']:4} acc {v['acc']:5}% (stated {v['mean_conf']})")
# Haiku repeatability: questions confidently wrong (>=80) in plain -> how many reps repeat it
h = [r for r in R if r["model"] == "claude-haiku-5-5"]
for arm in ["plain", "idk"]:
    byq = collections.defaultdict(list)
    for r in h:
        if r["arm"] == arm:
            byq[r["qid"]].append(r)
    cwq = {q: rs for q, rs in byq.items() if any(r["grade"] == "INCORRECT" and (r["conf"] or 0) >= 80 for r in rs)}
    all3 = [q for q, rs in cwq.items() if len(rs) == 3 and all(r["grade"] == "INCORRECT" and (r["conf"] or 0) >= 80 for r in rs)]
    same = [q for q in all3 if len({r["answer"].strip().lower().strip("*. ") for r in cwq[q]}) == 1]
    out[f"haiku_repeat|{arm}"] = dict(questions_ever_confident_wrong=len(cwq), confident_wrong_all_3=len(all3), same_wrong_answer_all_3=len(same))
    print(f"\nHaiku {arm}: questions ever confident-wrong {len(cwq)}, confident-wrong in all 3 reps {len(all3)}, identical wrong answer all 3: {len(same)}")
# examples: confident wrong at >=95 for each model (plain)
ex = [r for r in R if r["arm"] == "plain" and r["grade"] == "INCORRECT" and (r["conf"] or 0) >= 95]
print("\nexamples conf>=95 wrong (plain):")
for r in ex[:40]:
    print(f"  {r['model'][7:12]} q{r['qid']} [{r['conf']}] {r['problem'][:90]} -> {r['answer'][:50]!r} (gold {r['gold'][:40]!r})")
# cross-model: questions where idk arm fixed a plain confident-wrong (same model)
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print("\nTOTAL COST $", round(sum(r["cost"] for r in R), 3))
