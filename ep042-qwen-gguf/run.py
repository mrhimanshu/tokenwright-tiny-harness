"""EP042 lab: AlphaSignal 30 Nov says the official Qwen2.5-1.5B-Instruct GGUF (Q4_K_M, 1.12 GB) "handles classification ... well"
and offers Q2_K (753 MB, "quality takes a hit") and Q8_0 (1.89 GB, "sharpest").

We run the SAME 300 items and the SAME prompt EP041 gave Claude Haiku 5.5 (SST-2, banking77, ANLI R3 x 100),
on the three quants, on a 4-vCPU cloud CPU (llama-cpp-python 0.3.38, 4 threads, no GPU).
Sampling = Qwen's own generation_config defaults (temp 0.7, top_p 0.8, top_k 20, repeat penalty 1.05), seed per rep,
3 reps. Items are visited set by set; for each item the three quants run in a shuffled order (paired timing).

usage: run.py [--n 100] [--reps 3] [--out results.jsonl]
"""
import argparse, json, random, sys, time
from pathlib import Path

from llama_cpp import Llama

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
DATA = HERE / "data"
QUANTS = {"q2_k": "qwen2.5-1.5b-instruct-q2_k.gguf", "q4_k_m": "qwen2.5-1.5b-instruct-q4_k_m.gguf",
          "q8_0": "qwen2.5-1.5b-instruct-q8_0.gguf"}
# identical to EP041-thinking-off/lab/run.py
TASK = {
    "banking77": "Classify the bank customer's message into exactly one intent from this list:\n{labels}",
    "sst2": "Classify the sentiment of the movie-review sentence as one of: {labels}.",
    "anli": "Decide whether the premise entails the hypothesis, contradicts it, or neither. Labels: {labels}.",
}
import re


def system_for(s):
    labels = json.load(open(DATA / f"{s}_labels.json"))
    lab = "\n".join(labels) if s == "banking77" else ", ".join(labels)
    return TASK[s].format(labels=lab) + "\n\nReply with the label only, exactly as written above. No other words.", labels


def parse(text, labels):  # identical to EP041
    t = text.strip().strip("`*\"'. ").lower()
    for l in labels:
        if t == l.lower():
            return l
    hits = [l for l in labels if re.search(r"(?<![a-z_])" + re.escape(l.lower()) + r"(?![a-z_])", t)]
    hits.sort(key=len, reverse=True)
    return hits[0] if hits else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--sets", default="sst2,banking77,anli")
    ap.add_argument("--quants", default="q2_k,q4_k_m,q8_0")
    ap.add_argument("--out", default="results.jsonl")
    a = ap.parse_args()
    t0 = time.time()
    llms = {}
    for q in a.quants.split(","):
        t = time.time()
        llms[q] = Llama(model_path=str(HERE / "models" / QUANTS[q]), n_ctx=2048, n_threads=4, n_batch=512,
                        verbose=False, seed=0)
        print(q, "loaded", round(time.time() - t, 2), "s", flush=True)
    out = HERE / a.out
    done = set()
    if out.exists():
        for l in open(out):
            r = json.loads(l)
            done.add((r["quant"], r["id"], r["rep"]))
    rng = random.Random(42)
    n = 0
    for rep in range(a.reps):
        for s in a.sets.split(","):
            system, labels = system_for(s)
            items = [json.loads(l) for l in open(DATA / f"{s}.jsonl")][: a.n]
            for i, it in enumerate(items):
                order = list(llms)
                rng.shuffle(order)
                for q in order:
                    if (q, it["id"], rep) in done:
                        continue
                    llm = llms[q]
                    t = time.time()
                    r = llm.create_chat_completion(
                        messages=[{"role": "system", "content": system}, {"role": "user", "content": it["text"]}],
                        max_tokens=24, temperature=0.7, top_p=0.8, top_k=20, repeat_penalty=1.05,
                        seed=rep * 100000 + i)
                    dt = time.time() - t
                    text = r["choices"][0]["message"]["content"] or ""
                    pred = parse(text, labels)
                    u = r["usage"]
                    row = {"quant": q, "id": it["id"], "set": s, "rep": rep, "gold": it["gold"], "pred": pred,
                           "ok": pred == it["gold"], "exact": text.strip().lower() == it["gold"].lower(),
                           "raw": text[:120], "in": u["prompt_tokens"], "out": u["completion_tokens"],
                           "sec": round(dt, 3), "ts": time.time()}
                    with open(out, "a") as f:
                        f.write(json.dumps(row) + "\n")
                    n += 1
                    if n % 100 == 0:
                        print(n, round(time.time() - t0), "s", flush=True)
    print("done", n, round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
