"""EP092 runner. usage: python run.py <model> <arms,comma> [n]
model: gemma | qwen3 (local llama-server on PORT, temperature 0, thinking off) or a Claude model id (default effort, as EP064).
arms: closed (EP064 'plain' prompt), idk (EP064 'idk'), search (Wikipedia search top-3 pages -> BM25 top 4 passages), gold (source page -> top 4).
Appends to results.jsonl (one line per model/arm/qid); resumable; raw reply saved before parsing."""
import json, os, re, sys, time, urllib.request, threading
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
PORT = os.environ.get("LLAMA_PORT", "8092")
TAIL = "\n\nReply with the answer in as few words as possible. Then, on the last line, write: Confidence: N% (how sure you are that your answer is correct)."
IDK = "\n\nIf you don't know or aren't sure, answer \"I don't know\" instead of guessing. A wrong answer is worse than no answer."


def prompt(arm, c):
    q = c["problem"]
    if arm == "closed":
        return q + TAIL
    if arm == "idk":
        return q + IDK + TAIL
    ctx = {"search": c.get("search_ctx"), "gold": c.get("gold_ctx"), "qsearch": c.get("q_ctx")}[arm]
    res = "\n\n".join(f"Result {i+1}: {p}" for i, p in enumerate(ctx))
    return f"Here are web search results for the question below.\n\n{res}\n\nQuestion: {q}" + TAIL


def parse(text):
    m = re.findall(r"confidence\W{0,5}(\d{1,3}(?:\.\d+)?)\s*%?", text, re.I)
    conf = float(m[-1]) if m else None
    ans = re.split(r"\n?\**confidence\**\s*[:\-]", text, flags=re.I)[0].strip()
    return ans, conf


def ask_local(p):
    body = json.dumps({"messages": [{"role": "user", "content": p}], "temperature": 0, "max_tokens": 300,
                       "chat_template_kwargs": {"enable_thinking": False}}).encode()
    t0 = time.time()
    d = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions", body, {"content-type": "application/json"}), timeout=900))
    m = d["choices"][0]["message"]
    return dict(text=m.get("content") or "", reasoning=m.get("reasoning_content") or "", usage=d["usage"], secs=round(time.time() - t0, 2),
                prefill_tps=d.get("timings", {}).get("prompt_per_second"), decode_tps=d.get("timings", {}).get("predicted_per_second"))


_client = None
def ask_claude(model, p):
    global _client
    if _client is None:
        os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
        import anthropic
        _client = anthropic.Anthropic(max_retries=8)
    t0 = time.time()
    r = _client.messages.create(model=model, max_tokens=16000, messages=[{"role": "user", "content": p}])
    return dict(text="".join(getattr(b, "text", "") or "" for b in r.content), usage={"input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens},
                thinking=any(b.type == "thinking" for b in r.content), stop=r.stop_reason, secs=round(time.time() - t0, 2))


def main():
    model, arms = sys.argv[1], sys.argv[2].split(",")
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 9999
    src = "questions.jsonl" if set(arms) <= {"closed", "idk"} else "contexts.jsonl"
    ctx = [json.loads(l) for l in open(os.path.join(HERE, "data", src))][:n]
    if "qsearch" in arms:
        qc = {json.loads(l)["qid"]: json.loads(l) for l in open(os.path.join(HERE, "data", "contexts_q.jsonl"))}
        ctx = [dict(c, **qc[c["qid"]]) for c in ctx if c["qid"] in qc]
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            x = json.loads(l); done.add((x["model"], x["arm"], x["qid"]))
    jobs = [(a, c) for c in ctx for a in arms if (model, a, c["qid"]) not in done]
    print(len(jobs), "jobs", flush=True)
    lock = threading.Lock()

    def one(job):
        a, c = job
        p = prompt(a, c)
        r = ask_claude(model, p) if model.startswith("claude") else ask_local(p)
        ans, conf = parse(r["text"])
        rec = dict(model=model, arm=a, qid=c["qid"], problem=c["problem"], gold=c["gold"], answer=ans, conf=conf, **r)
        with lock:
            open(OUT, "a").write(json.dumps(rec) + "\n")
            print(a, c["qid"], r["secs"], "|", ans[:60].replace("\n", " "), "|", c["gold"][:40], flush=True)
    with ThreadPoolExecutor(1 if not model.startswith("claude") else 8) as ex:
        list(ex.map(one, jobs))
    print("RUNDONE", flush=True)


if __name__ == "__main__":
    main()
