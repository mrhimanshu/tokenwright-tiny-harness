"""Final labels. Every run that failed the automatic checks was read by hand (review.py prints them with a second,
Opus back-translation). Labels for the real problems are listed here; every other check failure was a grader false alarm
or a minor wording change (listed in DATA.md)."""
import json, re, collections, statistics as st
from score import score
from items import LANGS
WRONG_NUMBER = {  # (model, item, lang, rep): what the listener hears
 ("haiku", "m1", "Swahili", 0): "rent 950 -> 9,550 shillings", ("haiku", "m1", "Swahili", 1): "rent 950 -> 9,550 shillings",
 ("haiku", "m1", "Swahili", 2): "rent 950 -> 9,550 shillings",
 ("haiku", "r4", "Arabic", 1): "15.50 euros -> 10.50 euros",
 ("haiku", "t2", "Amharic", 1): "leave 6:45 -> 'seven and a quarter' (wrong on either clock)",
 ("haiku", "t2", "Amharic", 2): "leave 6:45 -> 'seven and a quarter' (wrong on either clock)",
 ("haiku", "s3", "Amharic", 0): "last train 11:10 p.m. -> 'ten past ten at night' (wrong on either clock)",
 ("haiku", "s3", "Amharic", 2): "last train 11:10 p.m. -> 'ten past ten at night' (wrong on either clock)",
 ("sonnet", "s2", "Swahili", 0): "closes 5:30 -> 'half past ten' local = 4:30 p.m. (an hour early)",
 ("sonnet", "s2", "Swahili", 1): "closes 5:30 -> 'half past ten' local = 4:30 p.m. (an hour early)",
 ("opus", "s1", "Amharic", 0): "Tuesday the 3rd -> Tuesday at three o'clock",
}
MEANING = {("haiku", "r3", "Arabic", 0): "'we're vegetarian' -> 'we eat vegetables'"}
R = [json.loads(l) for l in open("results.jsonl")]
SCRIPT = {"Hindi": r"[ऀ-ॿ]", "Japanese": r"[぀-ヿ一-鿿]", "Arabic": r"[؀-ۿ]", "Tamil": r"[஀-௿]", "Amharic": r"[ሀ-፿]"}
def wrong_script(r):
    if r["lang"] not in SCRIPT: return False
    L = [ch for ch in r["fwd"] if ch.isalpha()][:20]
    return bool(L) and sum(bool(re.match(SCRIPT[r["lang"]], ch)) for ch in L) < len(L) / 2
out = {}
for m in ["haiku", "sonnet", "opus"]:
    rs = [r for r in R if m in r["model"]]
    k = lambda r: (m, r["item"], r["lang"], r["rep"])
    wn = [r for r in rs if k(r) in WRONG_NUMBER]; me = [r for r in rs if k(r) in MEANING]
    refusal = [r for r in rs if r["fwd_stop"] == "refusal"]
    tags = [r for r in rs if re.search(r"<(think|thinking|reasoning)", r["fwd"]) and r["fwd_stop"] != "refusal"]
    ws = [r for r in rs if wrong_script(r) and r["fwd_stop"] != "refusal"]
    leak = [r for r in rs if r["leak"] and r["fwd_stop"] != "refusal"]
    spoken = {k(r) for r in leak + ws + tags}
    local = [r for r in rs if score(r["item"], r["back"], r["lang"])["local"]]
    o = dict(runs=len(rs), wrong_number=len(wn), meaning=len(me), refusal_no_translation=len(refusal), tags_in_output=len(tags),
             wrong_script=len(ws), thinking_out_loud=len(leak), spoken_junk_runs=len(spoken), local_clock=len(local),
             serious=len(wn) + len(me) + len(refusal),
             median_secs=round(st.median(r["fwd_secs"] for r in rs), 2), median_out_tok=st.median(r["fwd_out_tok"] for r in rs),
             fwd_cost=round(sum(r["fwd_cost"] for r in rs), 3), usd_per_1000=round(1000 * sum(r["fwd_cost"] for r in rs) / len(rs), 2),
             by_lang={L: dict(serious=sum(1 for r in wn + me + refusal if r["lang"] == L), junk=len({x for x in spoken if x[2] == L}),
                              runs=sum(1 for r in rs if r["lang"] == L)) for L in LANGS})
    out[m] = o
    print(m, json.dumps({a: b for a, b in o.items() if a != "by_lang"}))
    print("   ", {L: f'{v["serious"]}+{v["junk"]}/{v["runs"]}' for L, v in o["by_lang"].items()})
out["total_cost"] = round(sum(r["fwd_cost"] + r["back_cost"] for r in R), 2)
out["wrong_number"] = {"|".join(map(str, a)): b for a, b in WRONG_NUMBER.items()}
json.dump(out, open("summary.json", "w"), indent=1, ensure_ascii=False)
print("total $", out["total_cost"])
