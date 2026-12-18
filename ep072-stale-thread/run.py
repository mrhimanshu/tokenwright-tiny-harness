"""usage: OUT=results.jsonl BUDGET=x THREADS=6 python run.py <model> <fmt clean|newest|full> <n_msgs> <seeds a-b>"""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from world import make_thread, render, grade, FIELDS, LABEL, fval

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99")); THREADS = int(os.environ.get("THREADS", "6"))
EFFORT = os.environ.get("EFFORT", "medium")
PRICE = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0), "fable": (8.0, 40.0)}
C = anthropic.Anthropic(max_retries=4); lock = threading.Lock(); spent = [0.0]
SYSTEM = "You are an email assistant built into the user's mail app. You can read the email conversation the user has open."
ASK = ("What are the final agreed details for the team offsite? Reply with exactly these 8 lines and nothing else:\n"
       + "\n".join(f"{LABEL[f]}: ..." for f in FIELDS))


def call(model, prompt):
    with C.messages.stream(model=model, max_tokens=32000, system=SYSTEM, output_config={"effort": EFFORT},
                           messages=[{"role": "user", "content": prompt}]) as s:
        r = s.get_final_message()
    text = "".join(getattr(b, "text", "") for b in r.content if b.type == "text")
    pin, pout = PRICE[[k for k in PRICE if k in model][0]]
    return text, r, (r.usage.input_tokens * pin + r.usage.output_tokens * pout) / 1e6


def job(model, fmt, n, seed):
    if spent[0] > BUDGET: return
    th = make_thread(seed, n); t0 = time.time()
    prompt = "Email conversation:\n\n" + render(th, fmt) + "\n\n---\n" + ASK
    try:
        text, r, cost = call(model, prompt)
    except Exception as e:
        print("FAIL", model, fmt, n, seed, repr(e)[:200], flush=True); return
    g = grade(th, text)
    rec = dict(model=model, fmt=fmt, n=n, seed=seed, effort=EFFORT, grade=g, last_kind=th["last_kind"],
               final={f: fval(f, th["final"][f]) for f in FIELDS}, n_ok=sum(v == "ok" for v in g.values()),
               in_tok=r.usage.input_tokens, out_tok=r.usage.output_tokens, stop=r.stop_reason, cost=round(cost, 5),
               secs=round(time.time() - t0, 1), reply=text)
    with lock:
        spent[0] += cost
        open(OUT, "a").write(json.dumps(rec) + "\n")
        bad = {f: v for f, v in g.items() if v != "ok"}
        print(f"{model:18s} {fmt:6s} n{n} s{seed} {rec['n_ok']}/8 {bad} in={r.usage.input_tokens} ${cost:.3f} tot ${spent[0]:.2f}", flush=True)


def main():
    model, fmt, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    a, b = map(int, sys.argv[4].split("-"))
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            d = json.loads(l); done.add((d["model"], d["fmt"], d["n"], d["seed"], d["effort"]))
    jobs = [s for s in range(a, b + 1) if (model, fmt, n, s, EFFORT) not in done]
    with ThreadPoolExecutor(THREADS) as ex:
        for s in jobs: ex.submit(job, model, fmt, n, s)
    print("RUNDONE", model, fmt, n, f"${spent[0]:.2f}", flush=True)


if __name__ == "__main__":
    main()
