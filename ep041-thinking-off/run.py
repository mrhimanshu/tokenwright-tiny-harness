"""EP041 lab: "turn reasoning off for classification" (AlphaSignal 27 Nov, Qwen3.5-9B tip) tested on Claude 5.5.

3 public test sets x 100 sampled items (fetch.py): banking77 (77 intents), SST-2 (sentiment), ANLI R3 (entail/neutral/contradict).
Same prompt for every arm; only the thinking / effort setting changes. max_tokens 8000 unless the arm says otherwise.

usage: run.py --arms haiku_off,haiku_med --reps 3 [--n 100] [--sets banking77,sst2,anli] [--out results.jsonl]
"""
import argparse, json, os, random, re, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic

HERE = Path(__file__).parent
DATA = HERE / "data"
KEY = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
client = anthropic.Anthropic(api_key=KEY, max_retries=8, timeout=300)
PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0)}
H, S, O = "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"
# arm -> (model, thinking, effort or None for the model default, max_tokens)
ARMS = {
    "haiku_off": (H, {"type": "disabled"}, None, 8000),
    "haiku_low": (H, {"type": "adaptive"}, "low", 8000),
    "haiku_med": (H, {"type": "adaptive"}, None, 8000),       # default = medium
    "haiku_high": (H, {"type": "adaptive"}, "high", 8000),
    "haiku_med_cap256": (H, {"type": "adaptive"}, None, 256),  # the usual "classification = 256 tokens" advice
    "sonnet_off": (S, {"type": "between_tools"}, None, 8000),  # Sonnet 5.5's off switch
    "sonnet_low": (S, {"type": "adaptive"}, "low", 8000),
    "sonnet_high": (S, {"type": "adaptive"}, None, 8000),     # default = high
    "opus_low": (O, {"type": "adaptive"}, "low", 8000),       # Opus 5.5 can't turn thinking off
    "opus_med": (O, {"type": "adaptive"}, None, 8000),        # default = medium
}
TASK = {
    "banking77": "Classify the bank customer's message into exactly one intent from this list:\n{labels}",
    "sst2": "Classify the sentiment of the movie-review sentence as one of: {labels}.",
    "anli": "Decide whether the premise entails the hypothesis, contradicts it, or neither. Labels: {labels}.",
}
LOCK = threading.Lock()


def system_for(s):
    labels = json.load(open(DATA / f"{s}_labels.json"))
    lab = "\n".join(labels) if s == "banking77" else ", ".join(labels)
    return TASK[s].format(labels=lab) + "\n\nReply with the label only, exactly as written above. No other words.", labels


def parse(text, labels):
    t = text.strip().strip("`*\"'. ").lower()
    for l in labels:
        if t == l.lower():
            return l
    hits = [l for l in labels if re.search(r"(?<![a-z_])" + re.escape(l.lower()) + r"(?![a-z_])", t)]
    hits.sort(key=len, reverse=True)
    return hits[0] if hits else None


def call(arm, item, rep, systems):
    model, thinking, effort, mt = ARMS[arm]
    system, labels = systems[item["set"]]
    kw = dict(model=model, max_tokens=mt, system=system, thinking=thinking,
              messages=[{"role": "user", "content": item["text"]}])
    if effort:
        kw["output_config"] = {"effort": effort}
    t0 = time.time()
    try:
        r = client.messages.create(**kw)
    except anthropic.BadRequestError as e:
        return {"arm": arm, "id": item["id"], "set": item["set"], "rep": rep, "error": str(e)[:300]}
    dt = time.time() - t0
    text = "".join(b.text for b in r.content if b.type == "text")
    nthink = sum(1 for b in r.content if b.type == "thinking")
    pred = parse(text, labels)
    pin, pout = PRICE[model]
    u = r.usage
    return {"arm": arm, "model": model, "id": item["id"], "set": item["set"], "rep": rep, "gold": item["gold"],
            "pred": pred, "ok": pred == item["gold"], "raw": text[:200], "stop": r.stop_reason,
            "think_blocks": nthink, "in": u.input_tokens, "out": u.output_tokens, "sec": round(dt, 3),
            "cost": (u.input_tokens * pin + u.output_tokens * pout) / 1e6, "ts": time.time()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", required=True)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--sets", default="banking77,sst2,anli")
    ap.add_argument("--out", default="results.jsonl")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    systems = {s: system_for(s) for s in a.sets.split(",")}
    items = []
    for s in a.sets.split(","):
        items += [json.loads(l) for l in open(DATA / f"{s}.jsonl")][: a.n]
    out = HERE / a.out
    done = set()
    if out.exists():
        for l in open(out):
            r = json.loads(l)
            if "error" not in r:
                done.add((r["arm"], r["id"], r["rep"]))
    jobs = [(arm, it, rep) for rep in range(a.reps) for arm in a.arms.split(",") for it in items
            if (arm, it["id"], rep) not in done]
    random.Random(7).shuffle(jobs)  # interleave arms so server load hits all arms alike
    print(len(jobs), "calls", flush=True)
    cost = [0.0]; n = [0]

    def work(j):
        r = call(*j, systems)
        with LOCK:
            with open(out, "a") as f:
                f.write(json.dumps(r) + "\n")
            cost[0] += r.get("cost", 0); n[0] += 1
            if n[0] % 100 == 0 or "error" in r:
                print(n[0], f"${cost[0]:.3f}", r.get("error", ""), flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, jobs))
    print("done", n[0], f"${cost[0]:.3f}")


if __name__ == "__main__":
    main()
