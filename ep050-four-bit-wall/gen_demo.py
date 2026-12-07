"""EP050 greedy demo: the same two prompts (one GSM8K question, one coding request from EP005 t2_slug), temperature 0, thinking off,
each quant level. Saves gen_demo.jsonl. Server must be up on :8090 with the model given in TW_MODEL."""
import json, os, time, requests
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.environ["TW_MODEL"]
q0 = json.loads(open(os.path.join(HERE, "gsm8k_first40.jsonl")).readline())
P = {"math": q0["question"] + "\nSolve it step by step, briefly. End with a last line 'Answer: <number>'.",
     "code": "Write a Python function slugify(text) that lowercases text, drops apostrophes, turns every other run of non-alphanumeric characters into a single hyphen, and strips hyphens from the ends. Examples: \"What's new, in AI?\" -> \"whats-new-in-ai\"; \"GPT 6 vs Claude 5.5\" -> \"gpt-6-vs-claude-5-5\". Reply with only the code."}
for k, p in P.items():
    t = time.time()
    r = requests.post("http://127.0.0.1:8090/v1/chat/completions", json={"messages": [{"role": "user", "content": p}],
        "chat_template_kwargs": {"enable_thinking": False}, "max_tokens": int(os.environ.get("TW_MAXTOK", "220")), "temperature": 0, "top_k": 1, "seed": 1,
        "logprobs": True, "top_logprobs": 1}, timeout=3600).json()
    ch = r["choices"][0]
    toks = [x["token"] for x in (ch.get("logprobs") or {}).get("content") or []]
    row = {"model": M, "prompt": k, "text": ch["message"]["content"], "tokens": toks, "finish": ch.get("finish_reason"),
           "secs": round(time.time() - t, 1), "timings": r.get("timings")}
    open(os.path.join(HERE, "gen_demo.jsonl"), "a").write(json.dumps(row) + "\n")
    print(M, k, row["secs"], repr(row["text"][:300]), flush=True)
