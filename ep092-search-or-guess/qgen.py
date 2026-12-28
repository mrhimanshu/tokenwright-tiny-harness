"""Gemma writes its own Wikipedia search query for each of the first 100 questions (local server on 8092, temp 0, thinking off)."""
import json, os, urllib.request
H = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(H, "data", "queries.jsonl")
done = {json.loads(l)["qid"] for l in open(OUT)} if os.path.exists(OUT) else set()
P = "Write a short Wikipedia search query (2 to 6 words) that would find the page answering this question. Reply with the query only.\n\nQuestion: {q}"
for l in list(open(os.path.join(H, "data", "questions.jsonl")))[:100]:
    c = json.loads(l)
    if c["qid"] in done: continue
    body = json.dumps({"messages": [{"role": "user", "content": P.format(q=c["problem"])}], "temperature": 0, "max_tokens": 40, "chat_template_kwargs": {"enable_thinking": False}}).encode()
    d = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8092/v1/chat/completions", body, {"content-type": "application/json"}), timeout=300))
    q = (d["choices"][0]["message"].get("content") or "").strip().strip('"').split("\n")[0]
    open(OUT, "a").write(json.dumps({"qid": c["qid"], "query": q}) + "\n"); print(c["qid"], q, flush=True)
print("QGENDONE")
