"""EP049: how long does ONE agent turn take with thinking on (the mode every card benchmark used)?
First turn of t2_slug (same system prompt, tools, task), reasoning_effort medium and xhigh, max_tokens 2000. Appends think_results.jsonl."""
import json, os, sys, time, requests
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run_agent import TOOLS, URL, th, TASKS
effort, rep = sys.argv[1], int(sys.argv[2])
body = {"messages": [{"role": "system", "content": th.SYSTEM}, {"role": "user", "content": TASKS["t2_slug"]}], "tools": TOOLS,
        "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": effort}, "max_tokens": 2000, "seed": 7000 + rep,
        "temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0}
t = time.time(); r = requests.post(URL, json=body, timeout=7200).json(); secs = time.time() - t
m = r["choices"][0]["message"]; tm = r.get("timings", {})
row = dict(effort=effort, rep=rep, secs=round(secs, 1), finish=r["choices"][0].get("finish_reason"), prompt_n=tm.get("prompt_n"),
           cache_n=tm.get("cache_n"), predicted_n=tm.get("predicted_n"), tg_s=tm.get("predicted_per_second"),
           reasoning_chars=len(m.get("reasoning_content") or ""), tool_calls=[c["function"]["name"] for c in (m.get("tool_calls") or [])],
           content=(m.get("content") or "")[:300], reasoning_head=(m.get("reasoning_content") or "")[:600],
           reasoning_tail=(m.get("reasoning_content") or "")[-400:], ts=time.strftime("%FT%TZ", time.gmtime()))
open(os.path.join(HERE, "think_results.jsonl"), "a").write(json.dumps(row) + "\n")
print(json.dumps({k: row[k] for k in ("effort", "rep", "secs", "finish", "predicted_n", "reasoning_chars", "tool_calls")}))
