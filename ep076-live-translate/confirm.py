"""Re-back-translate every failed forward translation with Claude Opus 5.5 (second, independent back-translator) -> confirm.jsonl"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run
from score import score
R = [json.loads(l) for l in open("results.jsonl")]
done = set()
if os.path.exists("confirm.jsonl"):
    done = {(d["model"], d["item"], d["lang"], d["rep"]) for d in map(json.loads, open("confirm.jsonl"))}
todo = [r for r in R if not score(r["item"], r["back"])["ok"] and (r["model"], r["item"], r["lang"], r["rep"]) not in done]
print(len(todo), "to confirm")
def job(r):
    back, _, cost, _, _ = run.call("claude-opus-5-5", run.BACK_SYS.format(L=r["lang"]), r["fwd"])
    s = score(r["item"], back)
    rec = dict(model=r["model"], item=r["item"], lang=r["lang"], rep=r["rep"], opus_back=back, opus_ok=s["ok"], cost=cost)
    open("confirm.jsonl", "a").write(json.dumps(rec, ensure_ascii=False) + "\n")
with ThreadPoolExecutor(6) as ex: list(ex.map(job, todo))
print("CONFIRMDONE")
