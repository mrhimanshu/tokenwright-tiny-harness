"""usage: OUT=results.jsonl BUDGET=x python run.py <model> <arm blind|sighted> <seeds e.g. 0-9> [N]"""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from world import make_task, state_text, parse, grade, apply, LOC

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99")); THREADS = int(os.environ.get("THREADS", "5"))
EFFORT = os.environ.get("EFFORT", "medium"); CHUNK = 10
PRICE = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0), "fable": (8.0, 40.0)}
STOPS_TL = threading.local()
RENUM_TL = threading.local()
C = anthropic.Anthropic(max_retries=4); lock = threading.Lock(); spent = [0.0]
SYSTEM = ("You control a kitchen robot. Objects sit at locations. You get numbered instructions; carry them out in order. "
          "For every instruction write one line: the step number, a colon, then each object move as object>location, "
          "separated by semicolons (e.g. `7: mug>sink; plate>table`). Move objects only as the instruction requires. "
          "Output only these lines, one per instruction, nothing else.")


def call(model, prompt):
    with C.messages.stream(model=model, max_tokens=64000, system=SYSTEM, output_config={"effort": EFFORT},
                           messages=[{"role": "user", "content": prompt}]) as s:
        r = s.get_final_message()
    text = "".join(b.text for b in r.content if b.type == "text")
    pin, pout = PRICE[[k for k in PRICE if k in model][0]]
    STOPS_TL.v.append(r.stop_reason)
    return text, r.usage.input_tokens, r.usage.output_tokens, (r.usage.input_tokens * pin + r.usage.output_tokens * pout) / 1e6


def instr(task, a, b):
    return "\n".join(f"{i}. {task['steps'][i-1]['text']}" for i in range(a, b + 1))


def job(model, arm, seed, N):
    if spent[0] > BUDGET: return
    STOPS_TL.v = []; RENUM_TL.v = 0
    task = make_task(seed, N); t0 = time.time(); tin = tout = 0; cost = 0.0; replies = []
    try:
        if arm == "blind":
            p = (f"Starting positions:\n{state_text(task['start'])}\n\nInstructions ({N} steps):\n{instr(task, 1, N)}")
            text, i, o, c = call(model, p); tin += i; tout += o; cost += c; replies.append(text)
            moves = parse(text)
        else:
            moves = {}; st = dict(task["start"])
            for a in range(1, N + 1, CHUNK):
                b = min(N, a + CHUNK - 1)
                if arm == "diary":   # same as sighted, plus a written snapshot of the kitchen after every past step
                    snaps, cur = [], dict(task["start"])
                    for i in range(1, a):
                        cur = apply(cur, moves, [i])
                        snaps.append(f"{i}. {task['steps'][i-1]['text']}  ->  after: " + " | ".join(
                            f"{l}=" + (",".join(o for o in sorted(cur) if cur[o] == l) or "-") for l in LOC))
                    log = "\n".join(snaps)
                else:
                    log = "\n".join(f"{i}. {task['steps'][i-1]['text']}  ->  " + ("; ".join(f"{o}>{l}" for o, l in moves.get(i, [])) or "(no moves)")
                                    for i in range(1, a))
                p = (f"Starting positions (before step 1):\n{state_text(task['start'])}\n\n"
                     + (("Steps done so far, with the kitchen after each one:\n" if arm == "diary" else "Steps done so far, with the moves you made:\n") + log + "\n\n" if log else "")
                     + f"What the robot's camera sees right now (after step {a-1}):\n{state_text(st)}\n\n"
                     f"Next instructions:\n{instr(task, a, b)}")
                text, i, o, c = call(model, p); tin += i; tout += o; cost += c; replies.append(text)
                got = parse(text)
                if not any(a <= k <= b for k in got) and got and max(got) <= b - a + 1:
                    got = {k + a - 1: v for k, v in got.items()}   # replied 1..10 instead of a..b: map by position
                    RENUM_TL.v += 1
                for k in range(a, b + 1):
                    if k in got: moves[k] = got[k]
                st = apply(st, moves, range(a, b + 1))
    except Exception as e:
        print("FAIL", model, arm, seed, repr(e)[:200], flush=True); return
    g = grade(task, moves)
    rec = dict(model=model, arm=arm, seed=seed, N=N, effort=EFFORT, first_error=g["first_error"], local=g["local"],
               kinds=[s["kind"] for s in task["steps"]], in_tok=tin, out_tok=tout, cost=round(cost, 5),
               secs=round(time.time() - t0, 1), stops=STOPS_TL.v, renumbered=RENUM_TL.v, replies=replies)
    with lock:
        spent[0] += cost
        open(OUT, "a").write(json.dumps(rec) + "\n")
        print(f"{model:18s} {arm:7s} s{seed} first_error={g['first_error']} local={sum(g['local'])}/{N} ${cost:.3f} tot ${spent[0]:.2f}", flush=True)


def main():
    model, arm = sys.argv[1], sys.argv[2]
    a, b = map(int, sys.argv[3].split("-")); N = int(sys.argv[4]) if len(sys.argv) > 4 else 120
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            d = json.loads(l); done.add((d["model"], d["arm"], d["seed"], d["N"], d["effort"]))
    jobs = [s for s in range(a, b + 1) if (model, arm, s, N, EFFORT) not in done]
    with ThreadPoolExecutor(THREADS) as ex:
        for s in jobs: ex.submit(job, model, arm, s, N)
    print("RUNDONE", model, arm, f"${spent[0]:.2f}", flush=True)


if __name__ == "__main__":
    main()
