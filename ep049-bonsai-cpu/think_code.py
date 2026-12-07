"""EP049: one CODE-WRITING turn with thinking on (effort xhigh, as on the model card). Context = slugify run 1 up to the point where
it has read slug.py, the tests and run_tests.py (think_code_turn_messages.json, built from runs/t2_slug-nothink-1-*/transcript.json).
max_tokens 2000. Appends think_results.jsonl.  Usage: python think_code.py <rep>"""
import glob, json, os, sys, time, requests
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run_agent import TOOLS, URL

MP = os.path.join(HERE, "think_code_turn_messages.json")
if not os.path.exists(MP):
    src = json.load(open(glob.glob(os.path.join(HERE, "runs", "t2_slug-nothink-1-*", "transcript.json"))[0]))
    out, a = [], 0
    for x in src:
        if x["role"] == "assistant":
            a += 1
            if a == 3:
                break
        out.append(x)
    json.dump(out, open(MP, "w"), indent=1)
rep = int(sys.argv[1])
msgs = json.load(open(MP))
body = {"messages": msgs, "tools": TOOLS, "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "xhigh"}, "max_tokens": 2000,
        "seed": 9000 + rep, "temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0}
t = time.time(); r = requests.post(URL, json=body, timeout=7200).json(); secs = time.time() - t
m = r["choices"][0]["message"]; tm = r.get("timings", {})
row = dict(effort="xhigh", probe="code_turn", rep=rep, secs=round(secs, 1), finish=r["choices"][0].get("finish_reason"), prompt_n=tm.get("prompt_n"),
           cache_n=tm.get("cache_n"), prompt_ms=tm.get("prompt_ms"), predicted_n=tm.get("predicted_n"), predicted_ms=tm.get("predicted_ms"),
           tg_s=tm.get("predicted_per_second"), reasoning_chars=len(m.get("reasoning_content") or ""),
           tool_calls=[c["function"]["name"] for c in (m.get("tool_calls") or [])], content=(m.get("content") or "")[:300],
           reasoning_head=(m.get("reasoning_content") or "")[:600], reasoning_tail=(m.get("reasoning_content") or "")[-400:],
           ts=time.strftime("%FT%TZ", time.gmtime()))
open(os.path.join(HERE, "think_results.jsonl"), "a").write(json.dumps(row) + "\n")
print(json.dumps({k: row[k] for k in ("probe", "rep", "secs", "finish", "prompt_n", "predicted_n", "reasoning_chars", "tool_calls")}), flush=True)
