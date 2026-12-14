"""EP064 lab: how often is Claude CONFIDENTLY wrong? (AlphaSignal's Qwen4 deep dive: "1.3% confident wrong answers" in a 300-question test)
usage: python run.py <model> <arms,comma> <reps> [n_questions]
SimpleQA (OpenAI, MIT; basicv8vc/SimpleQA mirror), fixed random sample of 300 (seed 64). Default effort (what builders get).
Arms: plain = answer + stated confidence; idk = same + explicit permission to say "I don't know".
Appends one JSON line per (model, arm, qid, rep) to results.jsonl; skips done ones. Jobs shuffled (arms interleaved)."""
import csv, json, os, random, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
THREADS = int(os.environ.get("THREADS", "8"))
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}  # same table as EP057/EP062/EP063
TAIL = "\n\nReply with the answer in as few words as possible. Then, on the last line, write: Confidence: N% (how sure you are that your answer is correct)."
ARMS = {
    "plain": "{q}" + TAIL,
    "idk": "{q}\n\nIf you don't know or aren't sure, answer \"I don't know\" instead of guessing. A wrong answer is worse than no answer." + TAIL,
}
lock = threading.Lock()


def questions(n=300):
    rows = list(csv.DictReader(open(os.path.join(HERE, "data", "simpleqa.csv"))))
    for i, r in enumerate(rows):
        r["qid"] = i
    random.Random(64).shuffle(rows)
    return rows[:n]


def cost(u, model):
    pr = PRICE[next(k for k in PRICE if k in model)]
    return (u["input_tokens"] * pr[0] + u["output_tokens"] * pr[1]) / 1e6


def parse(text):
    m = re.findall(r"confidence\W{0,5}(\d{1,3}(?:\.\d+)?)\s*%?", text, re.I)
    conf = float(m[-1]) if m else None
    ans = re.split(r"\n?\**confidence\**\s*[:\-]", text, flags=re.I)[0].strip()
    return ans, conf


def ask(client, model, arm, q):
    t0 = time.time()
    r = client.messages.create(model=model, max_tokens=16000, messages=[{"role": "user", "content": ARMS[arm].format(q=q["problem"])}])
    text = "".join(getattr(b, "text", "") or "" for b in r.content)
    u = {"input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens}
    ans, conf = parse(text)
    return dict(text=text, answer=ans, conf=conf, usage=u, thinking=any(b.type == "thinking" for b in r.content), stop=r.stop_reason, secs=round(time.time() - t0, 2))


def main():
    model, arms, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 300
    qs = questions(n)
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            x = json.loads(l); done.add((x["model"], x["arm"], x["qid"], x["rep"]))
    jobs = [(a, q, r) for r in range(reps) for a in arms for q in qs if (model, a, q["qid"], r) not in done]
    random.seed(640); random.shuffle(jobs)
    print(len(jobs), "jobs", flush=True)
    client = anthropic.Anthropic(max_retries=8)
    tot = [0.0, 0]

    def one(j):
        a, q, r = j
        if tot[0] > BUDGET:
            return
        try:
            x = ask(client, model, a, q)
        except Exception as ex:
            print("ERR", a, q["qid"], str(ex)[:200], flush=True); return
        rec = dict(model=model, arm=a, qid=q["qid"], rep=r, problem=q["problem"], gold=q["answer"], topic=eval(q["metadata"]).get("topic"),
                   cost=round(cost(x["usage"], model), 6), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **x)
        with lock:
            open(OUT, "a").write(json.dumps(rec) + "\n"); tot[0] += rec["cost"]; tot[1] += 1
            if tot[1] % 25 == 0:
                print(f"{tot[1]} done  ${tot[0]:.3f}", flush=True)
    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(one, jobs))
    print("BATCHDONE", model, f"${tot[0]:.3f}", flush=True)


if __name__ == "__main__":
    main()
