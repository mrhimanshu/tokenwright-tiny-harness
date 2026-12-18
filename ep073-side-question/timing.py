"""timing.py: for INLINE runs, when did the agent answer each question (reply index after the question) and did it ever?
Owner question needs a file read; tests/files can be answered from context."""
import json, collections, os
from run import OWNER
R = [json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.jsonl"))]
out = {}
for model in sorted({x["model"] for x in R}):
    xs = [x for x in R if x["model"] == model and x["arm"] == "inline"]
    if not xs: continue
    c = collections.Counter(); delay = []; stops = collections.Counter(); stop_text = collections.Counter()
    for x in xs:
        name = OWNER[x["repo"]].split()[0]
        texts = x["texts"]
        last = texts[-1]["call"]
        ment = [t["call"] for t in texts if name in t["text"] and t["call"] >= 2]
        if not ment: c["never"] += 1
        elif ment[0] == 2: c["next reply"] += 1
        elif ment[0] == last: c["only in the final summary"] += 1
        else: c["later, mid-task"] += 1
        if ment: delay.append(ment[0] - 1)
        for s in x["stops_early"]:
            stops[s["after_question"]] += 1; stop_text[s["text"].strip()[:40]] += 1
    # which question preceded each stop
    pre = collections.Counter()
    for x in xs:
        for s in x["stops_early"]:
            qs = [q["id"] for q in x["qa"] if q.get("after_call") == s["call"] - 1]
            pre[",".join(qs)] += 1
    tests_asked = sum(1 for x in xs for q in x["qa"] if q["id"] == "tests")
    out[model] = dict(n=len(xs), owner_answer=dict(c), owner_delay_replies=delay, stops=dict(stops), stop_after=dict(pre), stop_texts=dict(stop_text), tests_asked=tests_asked)
    print(model, json.dumps(out[model]))
json.dump(out, open("timing.json", "w"), indent=1)
