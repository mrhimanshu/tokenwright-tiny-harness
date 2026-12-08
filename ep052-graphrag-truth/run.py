"""EP052: same agent, same questions, four retrieval setups.
  none   : no tools (the model's own knowledge)
  vector : search(query) -> top 5 section chunks (bge-small cosine)
  page   : vector + open_page(title) (read a whole article)
  graph  : page + links(title) (outgoing links and "what links here", with the sentence) = document-structure graph like NICD's
usage: python run.py <model> <arms,comma> <reps> [qids,comma]   -> results.jsonl (resumable)"""
import anthropic, json, os, re, sys, time, pathlib, threading, concurrent.futures as cf
import numpy as np

HERE = pathlib.Path(__file__).parent
key = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
client = anthropic.Anthropic(api_key=key, max_retries=6)
MODEL = sys.argv[1]
ARMS = sys.argv[2].split(",")
REPS = int(sys.argv[3])
SFX = os.environ.get("WIKI", "")
QS = json.load(open(HERE / f"questions{SFX}.json"))
if len(sys.argv) > 4:
    QS = [q for q in QS if q["id"] in sys.argv[4].split(",")]
MAX_CALLS = 15
LOCK = threading.Lock()

# ---------- corpus ----------
pages, chunks = {}, []
for f in sorted((HERE / f"wiki{SFX}").glob("*.md")):
    txt = f.read_text()
    title = txt.splitlines()[0][2:].strip()
    pages[title.lower()] = (title, txt)
    for sec in re.split(r"\n## ", txt)[1:]:
        name, body = sec.split("\n", 1)
        chunks.append({"title": title, "section": name, "text": body.strip()})
emb_file = HERE / f"chunk_emb{SFX}.npy"
from fastembed import TextEmbedding
EMB = TextEmbedding("BAAI/bge-small-en-v1.5", threads=2)
def embed(texts):
    return np.array(list(EMB.embed(texts)), dtype=np.float32)
if emb_file.exists() and np.load(emb_file).shape[0] == len(chunks):
    CE = np.load(emb_file)
else:
    CE = embed([f"{c['title']} - {c['section']}: {c['text']}" for c in chunks]); np.save(emb_file, CE)
CE /= np.linalg.norm(CE, axis=1, keepdims=True)
EMB_LOCK = threading.Lock()

LINK = re.compile(r"\[\[([^\]]+)\]\]")
outl, inl = {}, {}
for t, (title, txt) in pages.items():
    for sec in re.split(r"\n## ", txt)[1:]:
        name, body = sec.split("\n", 1)
        for sent in re.split(r"(?<=\.)\s+", body.strip()):
            for m in LINK.findall(sent):
                outl.setdefault(title, []).append((m, name, sent))
                inl.setdefault(m, []).append((title, name, sent))

def t_search(query, k=5):
    with EMB_LOCK:
        qe = embed(["Represent this sentence for searching relevant passages: " + query])[0]
    qe /= np.linalg.norm(qe)
    idx = np.argsort(-CE @ qe)[:k]
    return "\n\n".join(f"[{chunks[i]['title']} § {chunks[i]['section']}] {chunks[i]['text']}" for i in idx)

def t_open(title):
    p = pages.get(title.strip().strip("[]").lower())
    return p[1] if p else f"No page titled '{title}'. Use search to find the exact title."

def t_links(title):
    p = pages.get(title.strip().strip("[]").lower())
    if not p:
        return f"No page titled '{title}'."
    t = p[0]
    o = "\n".join(f"- {m} (in § {s}: \"{sent}\")" for m, s, sent in outl.get(t, [])) or "- none"
    i = "\n".join(f"- {src} (in § {s}: \"{sent}\")" for src, s, sent in inl.get(t, [])) or "- none"
    return f"Page: {t}\nLinks FROM this page:\n{o}\nPages that link TO this page:\n{i}"

TOOLS = {
    "search": ({"name": "search", "description": "Semantic search over the wiki. Returns the 5 most similar article sections, each labelled [Article title § Section].",
                "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False}}, lambda a: t_search(a["query"])),
    "search20": ({"name": "search", "description": "Semantic search over the wiki. Returns the 20 most similar article sections, each labelled [Article title § Section].",
                "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False}}, lambda a: t_search(a["query"], 20)),
    "open_page": ({"name": "open_page", "description": "Return the full text of one wiki article by its exact title.",
                   "input_schema": {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"], "additionalProperties": False}}, lambda a: t_open(a["title"])),
    "links": ({"name": "links", "description": "Graph query: for one article title, list the articles it links to and every article that links to it (\"what links here\"), each with the sentence containing the link.",
               "input_schema": {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"], "additionalProperties": False}}, lambda a: t_links(a["title"])),
}
ANSWER = {"name": "answer", "description": "Give your final answer. Call exactly once, at the end.",
          "input_schema": {"type": "object", "properties": {
              "items": {"type": "array", "items": {"type": "string"}, "description": "The answer: one item for a single name, town, river or number; every item for a list question. Use exact article titles. Empty if unknown."},
              "unknown": {"type": "boolean", "description": "true if the answer cannot be found or is not known; then items must be empty."}},
              "required": ["items", "unknown"], "additionalProperties": False}}
ARM_TOOLS = {"vector20": ["search20"], "none": [], "vector": ["search"], "page": ["search", "open_page"], "graph": ["search", "open_page", "links"]}
SYS_RAG = ("You answer questions about a private company wiki for a small province. Use only what the tools return, not outside knowledge. "
           "Questions may need several steps. When you are done, call the answer tool. If the wiki does not contain the answer, "
           "call answer with unknown=true instead of guessing.")
SYS_NONE = ("Answer the question from your own knowledge. You have no tools except the answer tool. "
            "If you do not know the answer, call answer with unknown=true instead of guessing.")

def episode(q, arm, rep):
    tools = [TOOLS[n][0] for n in ARM_TOOLS[arm]] + [ANSWER]
    msgs = [{"role": "user", "content": q["q"]}]
    usage = {"in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    calls, tool_chars, final, trace = 0, 0, None, []
    t0 = time.time()
    for turn in range(MAX_CALLS + 3):
        r = client.messages.create(model=MODEL, max_tokens=8000, system=SYS_NONE if arm == "none" else SYS_RAG,
                                   tools=tools, messages=msgs, cache_control={"type": "ephemeral"})
        usage["in"] += r.usage.input_tokens; usage["out"] += r.usage.output_tokens
        usage["cache_read"] += r.usage.cache_read_input_tokens or 0; usage["cache_write"] += r.usage.cache_creation_input_tokens or 0
        msgs.append({"role": "assistant", "content": r.content})
        uses = [b for b in r.content if b.type == "tool_use"]
        if not uses:
            msgs.append({"role": "user", "content": "Please call the answer tool now."})
            continue
        results = []
        for b in uses:
            if b.name == "answer":
                final = b.input
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": "ok"})
                continue
            calls += 1
            out = TOOLS["search20" if (b.name == "search" and arm == "vector20") else b.name][1](b.input) if calls <= MAX_CALLS else "Tool budget used up. Call answer now."
            tool_chars += len(out)
            trace.append([b.name, b.input])
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": out})
        if final is not None:
            break
        msgs.append({"role": "user", "content": results})
    rec = dict(model=MODEL, arm=arm, qid=q["id"], kind=q["kind"], rep=rep, gold=q["gold"], answer=final, calls=calls,
               tool_chars=tool_chars, usage=usage, secs=round(time.time() - t0, 1), trace=trace,
               ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    with LOCK, open(HERE / f"results{SFX}.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec

done = set()
if (HERE / f"results{SFX}.jsonl").exists():
    for l in open(HERE / f"results{SFX}.jsonl"):
        d = json.loads(l); done.add((d["model"], d["arm"], d["qid"], d["rep"]))
jobs = [(q, a, r) for r in range(REPS) for a in ARMS for q in QS if (MODEL, a, q["id"], r) not in done]
print(len(jobs), "episodes to run", flush=True)
with cf.ThreadPoolExecutor(6) as ex:
    for fut in cf.as_completed([ex.submit(episode, *j) for j in jobs]):
        try:
            d = fut.result()
            print(d["arm"], d["qid"], d["rep"], d["calls"], json.dumps(d["answer"])[:80], flush=True)
        except Exception as e:
            print("ERR", repr(e)[:300], flush=True)
print("RUNDONE", flush=True)
