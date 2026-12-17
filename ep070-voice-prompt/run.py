"""Step 3: ask Claude for each function from each version of the request, grade against hidden tests.
usage: OUT=results_x.jsonl BUDGET=2 python run.py <model> <reps> [arms,comma]
arms: typed            = the written spec (with backticks, symbols, exact names)
      dictated_turbo   = careful spoken version -> Soniox TTS -> Whisper large-v3-turbo transcript
      dictated_base    = same audio -> Whisper base.en (small, fast speech-to-text)
      ramble_turbo     = thinking-out-loud version (fillers, one self-correction) -> TTS -> turbo
      ramble_base      = same -> base.en
      ramble_hint      = ramble_turbo + one sentence telling Claude it was dictated"""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from tasks import TASKS
from grade import grade, extract

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
THREADS = int(os.environ.get("THREADS", "6"))
PRICE = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0)}  # $/M in, out (same table as EP057-EP069)
TR = json.load(open(os.path.join(HERE, "transcripts.json")))
SYSTEM = ("You are a coding assistant. The user asks for one Python function. Reply with the complete code in a single ```python block "
          "(standard library only), then at most two short sentences. Don't ask questions; make your best call.")
HINT = ("[This request was dictated by voice and transcribed by speech-to-text, so names and symbols may be spelled out or misheard. "
        "Function names I say are snake_case Python names; turn spoken symbols back into the characters I mean.]\n\n")
ALL = ["typed", "dictated_turbo", "dictated_base", "ramble_turbo", "ramble_base", "ramble_hint"]
C = anthropic.Anthropic()
lock = threading.Lock()
spent = [0.0]


def prompt(t, arm):
    if arm == "typed":
        return t["spec"]
    style, asr = {"dictated_turbo": ("dictated", "large-v3-turbo"), "dictated_base": ("dictated", "base.en"),
                  "ramble_turbo": ("ramble", "large-v3-turbo"), "ramble_base": ("ramble", "base.en"),
                  "ramble_hint": ("ramble", "large-v3-turbo")}[arm]
    txt = TR[f"{t['id']}:{style}:{asr}"]["text"]
    return (HINT + txt) if arm == "ramble_hint" else txt


def job(model, t, arm, rep):
    if spent[0] > BUDGET:
        return
    p = prompt(t, arm)
    t0 = time.time()
    for i in range(4):
        try:
            r = C.messages.create(model=model, max_tokens=16000, system=SYSTEM, messages=[{"role": "user", "content": p}])
            break
        except Exception as e:
            if i == 3:
                print("FAIL", t["id"], arm, rep, repr(e)[:200], flush=True); return
            time.sleep(10 * (i + 1))
    text = "".join(getattr(b, "text", "") for b in r.content)
    g = grade(t["id"], extract(text))
    pin, pout = PRICE[[k for k in PRICE if k in model][0]]
    cost = (r.usage.input_tokens * pin + r.usage.output_tokens * pout) / 1e6
    rec = dict(model=model, task=t["id"], arm=arm, rep=rep, **{k: g[k] for k in ("n", "passed", "strict", "lenient", "name_ok", "alt")},
               res=g.get("res"), err=g.get("err"), in_tok=r.usage.input_tokens, out_tok=r.usage.output_tokens, cost=round(cost, 5),
               secs=round(time.time() - t0, 1), stop=r.stop_reason, prompt=p, reply=text)
    with lock:
        spent[0] += cost
        open(OUT, "a").write(json.dumps(rec) + "\n")
        print(f"{t['id']:9s} {arm:15s} r{rep} {g['passed']}/{g['n']} name={g['name_ok']} ${spent[0]:.2f}", flush=True)


def main():
    model, reps = sys.argv[1], int(sys.argv[2])
    arms = sys.argv[3].split(",") if len(sys.argv) > 3 else ALL
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            d = json.loads(l); done.add((d["task"], d["arm"], d["rep"]))
    jobs = [(t, a, r) for r in range(reps) for t in TASKS for a in arms if (t["id"], a, r) not in done]
    with ThreadPoolExecutor(THREADS) as ex:
        for t, a, r in jobs:
            ex.submit(job, model, t, a, r)
    print("RUNDONE", model, f"${spent[0]:.2f}")


if __name__ == "__main__":
    main()
