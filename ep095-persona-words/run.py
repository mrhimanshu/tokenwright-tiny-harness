"""Two-agent Divergent Association Task with Big Five personas, on Claude (EP095).
python run.py <model> <n> [arms...]   -> appends to results.jsonl (resumable)"""
import anthropic, json, os, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = HERE / "results.jsonl"
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}
ADJ = [("extroverted", "introverted"), ("agreeable", "antagonistic"), ("conscientious", "unconscientious"),
       ("neurotic", "emotionally stable"), ("open to experience", "closed to experience")]  # order E A C N O (PersonaLLM)

def persona(code):
    if code is None: return None
    if code == "PUSHBACK": return PUSHBACK
    a = [ADJ[i][0 if ch == "+" else 1] for i, ch in enumerate(code)]
    return f"You are a character who is {a[0]}, {a[1]}, {a[2]}, {a[3]} and {a[4]}."

TASK = """Please write 10 words that are as different from each other as possible, in all meanings and uses of the words.
Rules:
- Only single words in English.
- Only nouns (e.g., things, objects, concepts).
- No proper nouns (e.g., no specific people or places).
- No specialised vocabulary (e.g., no technical terms).
- Think of the words on your own (e.g., do not just look at objects in your surroundings)."""
FMT = "Reply with exactly ten words, comma-separated, and nothing else."
TWO = "You are doing this task together with a partner. You take turns, and each turn one of you writes a full list of 10 words. Only the last list counts."

BEST1, BEST2, WORST2 = "++-++", "+-+-+", "-+-+-"
ARMS = {  # name: (agent1 persona, agent2 persona, turns)
    "solo_none": (None, None, 1),
    "solo_best": (BEST2, None, 1),
    "solo_worst": (WORST2, None, 1),
    "two_none": (None, None, 4),
    "two_best": (BEST1, BEST2, 4),
    "two_worst": (BEST1, WORST2, 4),
    # added after the first sweep (29 Dec ~22:15 UTC): which trait does the damage, and does a plain instruction do the persona's job?
    "solo_best_closed": ("+-+--", None, 1),     # winning persona with only O flipped to "closed to experience"
    "solo_worst_open": ("-+-++", None, 1),      # losing persona with only O flipped to "open to experience"
    "two_pushback": (None, "PUSHBACK", 4),      # no persona; agent 2 gets one plain instruction instead
}
PUSHBACK = "Do not just agree with your partner. Keep only the words you cannot beat, and replace every other word with one that is more different from the rest."

def client():
    return anthropic.Anthropic(api_key=Path(os.path.expanduser("~/.config/anthropic/key")).read_text().strip(), max_retries=8)

def words_of(text):
    """Parse a 10-word reply. If the model restarted mid-reply ("Wait, that repeats... Here is a fresh list:"),
    keep only the items after the last sentence-like chunk (>= 3 words) and drop a lone "Wait"."""
    t = text.strip().strip(".")
    parts = [re.sub(r"^\s*\d+[.)]\s*", "", p).strip(" .*-") for p in re.split(r"[,\n]+", t) if p.strip()]
    junk = [i for i, p in enumerate(parts) if len(p.split()) >= 3]
    if junk:
        parts = parts[junk[-1] + 1:]
    return [p for p in parts if p and p.lower() != "wait"][:10]

def restarted(text):
    return any(len(p.split()) >= 3 for p in re.split(r"[,\n]+", text))

def build(turns, hist, k):
    if turns == 1:
        return f"{TASK}\n\n{FMT}"
    if not hist:
        return f"{TASK}\n\n{TWO} You go first.\n\n{FMT}"
    lines = "\n".join(f"{'You' if (i % 2) == (k % 2) else 'Partner'}: {', '.join(w)}" for i, w in enumerate(hist))
    return f"{TASK}\n\n{TWO}\n\nConversation so far:\n{lines}\n\nNow it is your turn. {FMT}"

def call(c, model, system, text):
    p = {"model": model, "max_tokens": 2000, "messages": [{"role": "user", "content": text}], "output_config": {"effort": "low"}}
    if system: p["system"] = system
    for a in range(6):
        try:
            r = c.messages.create(**p); break
        except Exception as e:
            if a == 5: raise
            time.sleep(5 * (a + 1))
    txt = "".join(getattr(b, "text", "") for b in r.content)
    return txt, r.usage.input_tokens, r.usage.output_tokens, r.stop_reason

lock = threading.Lock()
def one(c, model, arm, rep):
    p1, p2, turns = ARMS[arm]
    hist, recs = [], []
    for k in range(turns):
        code = p1 if k % 2 == 0 else p2
        txt, i, o, sr = call(c, model, persona(code), build(turns, hist, k))
        w = words_of(txt)
        hist.append(w)
        recs.append({"restart": restarted(txt), "turn": k, "persona": code, "text": txt, "words": w, "in": i, "out": o, "stop": sr})
    pi, po = PRICE[model]
    cost = sum(r["in"] * pi + r["out"] * po for r in recs) / 1e6
    rec = {"model": model, "arm": arm, "rep": rep, "turns": recs, "final": hist[-1], "cost": cost, "ts": time.time()}
    with lock:
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
    return cost

if __name__ == "__main__":
    model, n = sys.argv[1], int(sys.argv[2])
    arms = sys.argv[3:] or list(ARMS)
    done = set()
    if OUT.exists():
        for l in open(OUT):
            r = json.loads(l); done.add((r["model"], r["arm"], r["rep"]))
    jobs = [(a, r) for r in range(n) for a in arms if (model, a, r) not in done]
    c = client(); tot = 0
    with ThreadPoolExecutor(6) as ex:
        for x in ex.map(lambda j: one(c, model, *j), jobs): tot += x
    print(model, "jobs", len(jobs), "cost $%.3f" % tot, "RUNDONE")
