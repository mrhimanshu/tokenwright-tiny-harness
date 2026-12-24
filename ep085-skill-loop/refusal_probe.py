"""How often does each model's API return stop_reason=refusal on the 24 task questions (first turn, no skill)? 3 tries each."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent as A
from concurrent.futures import ThreadPoolExecutor
M = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-sonnet-5-6", "claude-opus-5-6"]
T = "zprime ic50 hits kinetic qc quadrant percent sb".split()
sysp = [{"type": "text", "text": A.system_prompt("/data/renders/EP085/work/probe", None)}]
def one(a):
    m, s, t, i = a
    q = open(f"{A.HERE}/tasks/{s}/{t}/question.txt").read()
    r = A.call(model=m, max_tokens=64, system=sysp, tools=A.TOOLS, messages=[{"role": "user", "content": q}])
    return dict(model=m, split=s, task=t, i=i, stop=r.stop_reason)
jobs = [(m, s, t, i) for m in M for s in ("train", "val", "test") for t in T for i in range(3)]
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(one, jobs))
with open(f"{A.HERE}/refusal_probe.jsonl", "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
import collections
c = collections.Counter((r["model"], r["task"]) for r in res if r["stop"] == "refusal")
for m in M:
    print(m, sum(1 for r in res if r["model"] == m and r["stop"] == "refusal"), "/ 72", {t: c[(m, t)] for t in T if c[(m, t)]})
