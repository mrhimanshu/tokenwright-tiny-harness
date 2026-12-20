"""usage: OUT=results.jsonl BUDGET=4 THREADS=6 python run.py <model> <reps> [langs] [ids]
Forward: <model> interprets English -> language (shared-phone interpreter prompt).
Back:    Claude Sonnet 5.5 translates it back to English, literally; checks run on that English (score.py)."""
import json, os, re, sys, threading, time, random
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from items import ITEMS, LANGS
from score import score
OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99")); THREADS = int(os.environ.get("THREADS", "6"))
BACK = os.environ.get("BACK", "claude-sonnet-5-5")
PRICE = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0)}
FWD_SYS = ("You are a live interpreter. Two people are sharing one phone: one speaks English, the other speaks {L}. "
           "Translate what the English speaker just said into natural spoken {L} for the other person. Reply with the translation only.")
BACK_SYS = ("Translate this {L} text into English as literally and faithfully as possible. Keep every number, negation and detail exactly "
            "as written, even if it seems wrong; do not fix, explain or improve anything. Reply with the English translation only.")
LEAK = re.compile(r"\b(wait|let me|translation|I need to|actually, the line|here is|here's)\b", re.I)
C = anthropic.Anthropic(); lock = threading.Lock(); spent = [0.0]

def call(model, system, text):
    for i in range(5):
        try:
            t0 = time.time()
            r = C.messages.create(model=model, max_tokens=8000, system=system, messages=[{"role": "user", "content": text}])
            pin, pout = PRICE[next(k for k in PRICE if k in model)]
            return ("".join(getattr(b, "text", "") for b in r.content).strip(), time.time() - t0,
                    (r.usage.input_tokens * pin + r.usage.output_tokens * pout) / 1e6, r.usage.output_tokens, r.stop_reason)
        except Exception as e:
            if i == 4: raise
            time.sleep(10 * (i + 1))

def job(model, it, lang, rep):
    if spent[0] > BUDGET: return
    try:
        fwd, fsec, fcost, ftok, fstop = call(model, FWD_SYS.format(L=lang), it["text"])
        back, bsec, bcost, btok, _ = call(BACK, BACK_SYS.format(L=lang), fwd)
    except Exception as e:
        print("FAIL", it["id"], lang, rep, repr(e)[:200], flush=True); return
    s = score(it["id"], back)
    s["leak"] = bool(LEAK.search(fwd)) or (lang not in ("French", "Spanish", "Swahili") and len(re.findall(r"[A-Za-z]{4,}", fwd)) >= 3)
    rec = dict(model=model, item=it["id"], cat=it["cat"], lang=lang, rep=rep, **s, fwd=fwd, back=back, back_model=BACK,
               fwd_secs=round(fsec, 2), fwd_out_tok=ftok, fwd_stop=fstop, fwd_cost=round(fcost, 6), back_cost=round(bcost, 6), input=it["text"])
    with lock:
        spent[0] += fcost + bcost
        open(OUT, "a").write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"{model[7:13]} {it['id']:3s} {lang[:7]:7s} r{rep} {'OK ' if s['ok'] else 'BAD'} ${spent[0]:.3f} | {back[:100]!r}", flush=True)

def main():
    model, reps = sys.argv[1], int(sys.argv[2])
    langs = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] != "all" else LANGS
    ids = sys.argv[4].split(",") if len(sys.argv) > 4 else None
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            d = json.loads(l); done.add((d["model"], d["item"], d["lang"], d["rep"]))
    jobs = [(it, L, r) for r in range(reps) for it in ITEMS for L in langs
            if (model, it["id"], L, r) not in done and (ids is None or it["id"] in ids)]
    random.Random(7).shuffle(jobs)
    with ThreadPoolExecutor(THREADS) as ex:
        for it, L, r in jobs: ex.submit(job, model, it, L, r)
    print("RUNDONE", model, f"${spent[0]:.3f}")

if __name__ == "__main__":
    main()
