"""EP101 lab: is Claude's max effort ever worth it over high? (Grok 5: high = max = 60 on AA index at 43% of the cost)
usage: python run.py <model> <efforts,comma> <reps> [filter: family or id prefix, comma] ; env MAXTOK (default 64000), WORKERS (6)
One single-turn call per (model, effort, item, rep); output_config.effort; streamed. Appends results.jsonl; skips done keys. Jobs shuffled."""
import json, os, sys, time, random, re, ast, threading, concurrent.futures as cf
from fractions import Fraction
from collections import Counter
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
C = anthropic.Anthropic(max_retries=8, timeout=1800)
HERE = os.path.dirname(os.path.abspath(__file__))
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}
ITEMS = json.load(open(os.environ.get("ITEMS", os.path.join(HERE, "items.json"))))
OUT = os.path.join(HERE, os.environ.get("OUTFILE", "results.jsonl")); LOCK = threading.Lock()

def ev(node):
    if isinstance(node, ast.Expression): return ev(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, int): USED.append(node.value); return Fraction(node.value)
    if isinstance(node, ast.BinOp):
        a, b = ev(node.left), ev(node.right)
        if isinstance(node.op, ast.Add): return a + b
        if isinstance(node.op, ast.Sub): return a - b
        if isinstance(node.op, ast.Mult): return a * b
        if isinstance(node.op, ast.Div): return a / b
    raise ValueError("bad expr")

def score(item, text):
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    last = lines[-1] if lines else ""
    try:
        if item["family"] == "mult":
            got = re.sub(r"[^0-9]", "", last.replace("**", ""))
            return dict(ok=got == item["answer"], got=got[:40])
        if item["family"] == "sudoku":
            rows = [re.sub(r"[^0-9]", "", l) for l in lines]; rows = [r for r in rows if len(r) == 9][-9:]
            got = "".join(rows)
            return dict(ok=got == item["answer"], cells=sum(1 for a, b in zip(got, item["answer"]) if a == b), cells_total=81)
        if item["family"] == "zebra":
            m = None
            for mm in re.finditer(r"\{[^{}]*\}", text, re.S): m = mm
            got = json.loads(m.group(0)) if m else {}
            norm = lambda d: {k.lower().strip(): [str(x).lower().strip() for x in v] for k, v in d.items()}
            g, a = norm(got), norm(item["answer"])
            cells = sum(1 for c in a for i in range(len(a[c])) if c in g and i < len(g[c]) and g[c][i] == a[c][i])
            tot = sum(len(v) for v in a.values())
            return dict(ok=all(g.get(c) == a[c] for c in a), cells=cells, cells_total=tot)
        if item["family"] == "countdown":
            expr = last.strip("`$ ").replace("×", "*").replace("÷", "/").replace("−", "-")
            expr = expr.split("=")[0] if "=" in expr and not expr.strip().startswith("=") else expr.lstrip("= ")
            global USED
            USED = []
            val = ev(ast.parse(expr, mode="eval"))
            okn = not (Counter(USED) - Counter(item["answer"]["nums"]))
            return dict(ok=bool(okn and val == item["answer"]["target"]), got=expr[:80], val=str(val), nums_ok=okn)
    except Exception as e:
        return dict(ok=False, err=str(e)[:80], got=last[:80])

def one(model, effort, item, rep):
    mt = int(os.environ.get("MAXTOK", "128000")); t0 = time.time()
    with C.messages.stream(model=model, max_tokens=mt, messages=[{"role": "user", "content": item["prompt"]}], output_config={"effort": effort}) as st:
        r = st.get_final_message()
    secs = time.time() - t0
    text = "".join(b.text for b in r.content if b.type == "text")
    think = "".join(getattr(b, "thinking", "") or "" for b in r.content if b.type == "thinking")
    u = r.usage; pi, po = PRICE[model]
    cost = (u.input_tokens * pi + u.output_tokens * po) / 1e6
    sc = score(item, text) if r.stop_reason != "max_tokens" or text else dict(ok=False, err="max_tokens, no text")
    rec = dict(model=model, effort=effort, id=item["id"], family=item["family"], level=item["level"], rep=rep, max_tokens=mt, stop=r.stop_reason,
               in_tok=u.input_tokens, out_tok=u.output_tokens, think_chars=len(think), text_chars=len(text), secs=round(secs, 1), cost=round(cost, 5),
               text_tail=text[-300:], ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **sc)
    with LOCK:
        open(OUT, "a").write(json.dumps(rec) + "\n")
    print(f"{model[7:]} {effort:6} {item['id']:13} r{rep} ok={rec['ok']!s:5} out={u.output_tokens:6} {secs:6.1f}s ${cost:.3f} {r.stop_reason}", flush=True)
    return rec

if __name__ == "__main__":
    model, efforts, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    flt = sys.argv[4].split(",") if len(sys.argv) > 4 else None
    items = [it for it in ITEMS if not flt or any(it["family"] == f or it["id"].startswith(f) for f in flt)]
    items = [it for it in items if int(it["id"].rsplit("_", 1)[1]) < int(os.environ.get("PER", "99"))]
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            x = json.loads(l); done.add((x["model"], x["effort"], x["id"], x["rep"]))
    jobs = [(e, it, r) for r in range(int(os.environ.get("REP0", "0")), reps) for e in efforts for it in items if (model, e, it["id"], r) not in done]
    random.Random(7).shuffle(jobs)
    print(len(jobs), "jobs", flush=True)
    with cf.ThreadPoolExecutor(int(os.environ.get("WORKERS", "6"))) as ex:
        futs = [ex.submit(one, model, e, it, r) for e, it, r in jobs]
        for f in cf.as_completed(futs):
            try: f.result()
            except Exception as e: print("ERR", repr(e)[:200], flush=True)
