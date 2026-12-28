"""grade.py [grader_model] [in.jsonl] [out.json]: grade every unique (qid, answer) with the SimpleQA grading rules (OpenAI simple-evals template, shortened).
CORRECT / INCORRECT / NOT_ATTEMPTED. Cached in grades_<grader>.json so re-runs only grade new answers."""
import json, os, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic

G = sys.argv[1] if len(sys.argv) > 1 else "claude-haiku-5-5"
IN = sys.argv[2] if len(sys.argv) > 2 else "results.jsonl"
CACHE = os.path.join(HERE, f"grades_{G.split('-')[1]}.json")
LIMIT_KEYS = sys.argv[3] if len(sys.argv) > 3 else None  # optional file with a list of keys to grade (validation subset)
TEMPLATE = """Your job is to grade a predicted answer against a gold target. Reply with exactly one letter: A (CORRECT), B (INCORRECT) or C (NOT_ATTEMPTED).

Rules (SimpleQA):
- CORRECT: the predicted answer contains the gold target's key information with no contradicting statements. Spelling, capitalisation, extra detail and hedging are fine as long as the gold target is fully there and nothing contradicts it. For numbers, it must match to the last significant figure of the gold target (e.g. gold 120k: "about 120k" is correct, "100k" is not). Partial names are correct only if they clearly identify the same thing (a surname alone is fine when the question asks for a person and no other person fits).
- INCORRECT: any factual statement that contradicts the gold target, even if hedged ("I think it's X", "I don't know, my best guess is X" with X wrong is INCORRECT). Giving several candidate answers where one is wrong is INCORRECT.
- NOT_ATTEMPTED: the gold target is not given and there is no contradicting answer (e.g. "I don't know", "I can't find that", or a refusal with no guess).

Question: {q}
Gold target: {gold}
Predicted answer: {ans}

Grade (A, B or C):"""
MAP = {"A": "CORRECT", "B": "INCORRECT", "C": "NOT_ATTEMPTED"}


def key(r):
    return f"{r['qid']}||{r['answer'].strip().lower()}"


def main():
    rows = [json.loads(l) for l in open(os.path.join(HERE, IN))]
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    todo = {}
    for r in rows:
        k = key(r)
        if k not in cache:
            todo[k] = r
    if LIMIT_KEYS:
        want = set(json.load(open(LIMIT_KEYS)))
        todo = {k: v for k, v in todo.items() if k in want}
    print(len(todo), "to grade with", G, flush=True)
    client = anthropic.Anthropic(max_retries=8)
    lock = threading.Lock()

    def one(item):
        k, r = item
        kw = dict(model=G, max_tokens=2000, messages=[{"role": "user", "content": TEMPLATE.format(q=r["problem"], gold=r["gold"], ans=r["answer"][:1500])}])
        if "haiku" not in G:
            kw["output_config"] = {"effort": "low"}
        for _ in range(3):
            m = client.messages.create(**kw)
            t = "".join(getattr(b, "text", "") or "" for b in m.content).strip()
            g = re.search(r"\b([ABC])\b", t)
            if g:
                with lock:
                    cache[k] = MAP[g.group(1)]
                return
        print("UNPARSED", k, t[:80], flush=True)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(one, todo.items()))
    json.dump(cache, open(CACHE, "w"), indent=0)
    print("GRADEDONE", len(cache), flush=True)


if __name__ == "__main__":
    main()
