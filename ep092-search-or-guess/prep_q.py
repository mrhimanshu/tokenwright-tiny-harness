"""Contexts from Gemma's own query: Wikipedia search(query) top 3 -> passages -> BM25 top 4 (ranked against the question, as prep.py). -> data/contexts_q.jsonl"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from prep import page_text, search, passages, bm25_top, norm
OUT = os.path.join(H, "data", "contexts_q.jsonl")
done = {json.loads(l)["qid"] for l in open(OUT)} if os.path.exists(OUT) else set()
ctx = {json.loads(l)["qid"]: json.loads(l) for l in open(os.path.join(H, "data", "contexts.jsonl"))}
for l in open(os.path.join(H, "data", "queries.jsonl")):
    q = json.loads(l)
    if q["qid"] in done: continue
    c = ctx[q["qid"]]
    titles = search(q["query"]) if q["query"] else []
    docs = [page_text(t) for t in titles]
    qctx = bm25_top(c["problem"], sum((passages(d) for d in docs), []))
    rec = dict(qid=q["qid"], query=q["query"], q_titles=[d["title"] for d in docs], q_hit=c["gold_title"] in [d["title"] for d in docs],
               q_ctx=qctx, ans_in_q=bool(norm(c["gold"])) and norm(c["gold"]) in norm(" ".join(qctx)))
    open(OUT, "a").write(json.dumps(rec) + "\n"); print(q["qid"], rec["q_hit"], rec["ans_in_q"], flush=True)
print("PREPQDONE")
