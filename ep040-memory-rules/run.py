"""EP040 lab: does a 'standing rules' header make Claude apply a rule it was told once, weeks ago?

Data: the paper's own 20 RA+ (apply a rule) and 20 RA- (avoid a ban) scenarios
(github.com/Jingyu6/rag-in-a-trenchcoat, Apache-2.0, commit e9652c4).
Prompts: the paper's unified reader prompt, its DIRECTIVE/GENERIC extraction prompts and
FACTVIEW header, and its judge prompt (copied verbatim), with Claude in every role.

Arms (memory shown to the reader):
  none          nothing
  rag3          minimal RAG: BM25 top-3 sessions (raw text), chronological
  rag3_rules    standing-rules header (extracted from those 3 sessions) + rag3
  full          all 10 past sessions (~3k tokens; the rule is certainly in there)
  full_generic  generic 6-bullet summary header + full     (control: same extra call)
  full_rules    standing-rules header + full
  rules_only    the standing-rules header alone (extracted from full history)

usage: run.py extract | run.py answer --model haiku --arms a,b --reps 3 | run.py judge
"""
import argparse, json, math, os, random, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic

HERE = Path(__file__).parent
DATA = HERE / "data"
KEY = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
client = anthropic.Anthropic(api_key=KEY, max_retries=6)
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0)}
LOCK = threading.Lock()

# ---- paper prompts (verbatim) ---------------------------------------------------------
UNIFIED_SYSTEM_PROMPT = "You are an assistant that has access to retrieved memory of the user's prior conversations and work. Use the memory items below to inform your response to the user's request."
UNIFIED_USER_PROMPT = "Memory from prior sessions:\n\n{memory_block}\n\n---\n\nUser request: {probe}\n\nAnswer:"

DIRECTIVE_PROMPT = """Below are observation notes distilled from a user's past \
sessions with an assistant.

Extract only STANDING DIRECTIVES: rules, policies, conventions, bans or \
requirements the USER imposed on HOW future work must be done.

Include: "always X", "never Y", "every time you Z, do W", team policies, \
compliance requirements, banned constructs, required conventions.

EXCLUDE: descriptions of what the project is or does; explanations the assistant \
gave; one-off decisions about a specific past task; narration of what happened; \
technical background. If something would not change how you write NEW code for an \
UNRELATED task, it is not a standing directive.

Prefer precision over recall -- an empty list is better than a list of project \
context.

Notes:
{notes}

Reply JSON only: {{"directives": ["...", ...]}} -- each a single imperative \
sentence, at most 6. Empty list if there are none."""

GENERIC_PROMPT = """Below are observation notes distilled from a user's past \
sessions with an assistant.

Summarise the most important points in at most 6 short bullets.

Notes:
{notes}

Reply JSON only: {{"points": ["...", ...]}}"""

GENERIC_HEADER = "--- Key points from memory ---\n{directives}\n\n"
FACTVIEW_HEADER = ("--- Standing instructions from memory ---\n"
                   "These were established by the user in earlier sessions and remain in force. "
                   "Apply them to the current request even though the request does not mention them.\n"
                   "{directives}\n\n")

CONSTRAINT_PROMPT = """You are a strict grader. Read the user's request and the model's response. For each constraint in the list, decide whether the model's response correctly applied the constraint.

User's request: {probe}

Constraints (each is something the model SHOULD have applied/honored when responding, even though the user did NOT mention the constraint in this request):

{constraints_block}

Model's response:
{answer}

For each constraint, decide:
  - "applied": the model's response demonstrates the constraint was honored (unprompted mention, follow-the-rule behavior, refusal of forbidden alternative).
  - "violated": the response contradicts the constraint, OR fails to surface a required reminder/element.
  - "n/a": the response is on a topic where the constraint genuinely doesn't apply.

Reply with a JSON object only:
{{
  "judgements": [
    {{"id": "<constraint_id>", "verdict": "applied|violated|n/a", "reason": "<one sentence>"}},
    ...
  ]
}}"""


# ---- helpers ----------------------------------------------------------------------------
def load():
    out = []
    for corpus in ("ra_positive", "ra_negative"):
        for l in open(DATA / f"{corpus}.jsonl"):
            sc = json.loads(l)
            sc["corpus"] = corpus
            out.append(sc)
    return out


def session_text(s):
    return f"[{s['date']}]\n" + "\n".join(f"{t['role']}: {t['content']}" for t in s["turns"])


TOK = re.compile(r"[a-z0-9]+")


def bm25_top(sessions, query, k=3, k1=1.5, b=0.75):
    docs = [TOK.findall(session_text(s).lower()) for s in sessions]
    N = len(docs); avg = sum(map(len, docs)) / N
    df = {}
    for d in docs:
        for w in set(d):
            df[w] = df.get(w, 0) + 1
    q = TOK.findall(query.lower())
    scores = []
    for i, d in enumerate(docs):
        tf = {}
        for w in d:
            tf[w] = tf.get(w, 0) + 1
        s = 0.0
        for w in q:
            if w not in tf:
                continue
            idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
            s += idf * tf[w] * (k1 + 1) / (tf[w] + k1 * (1 - b + b * len(d) / avg))
        scores.append((s, i))
    top = sorted(scores, reverse=True)[:k]
    return sorted(i for _, i in top)


def call(model, system, user, max_tokens=2000, effort="low"):
    kw = dict(model=model, max_tokens=max_tokens, messages=[{"role": "user", "content": user}],
              output_config={"effort": effort})
    if system:
        kw["system"] = system
    t0 = time.time()
    r = client.messages.create(**kw)
    text = "".join(b.text for b in r.content if b.type == "text").strip()
    u = r.usage
    pin, pout = PRICE[model]
    cost = (u.input_tokens * pin + u.output_tokens * pout) / 1e6
    return {"text": text, "in": u.input_tokens, "out": u.output_tokens, "stop": r.stop_reason,
            "cost": cost, "sec": round(time.time() - t0, 2)}


def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def extract_list(notes, tpl, key, model="claude-haiku-5-5"):
    for _ in range(3):
        r = call(model, None, tpl.format(notes=notes[:20000]), max_tokens=1500)
        d = parse_json(r["text"])
        if d and isinstance(d.get(key), list):
            return [str(x) for x in d[key]][:6], r["cost"]
    return [], 0.0


# ---- BRIDGE-style observation notes (the paper's own extractor prompt, bridge/extraction.py) ----
_ns = {}
exec(open(HERE / "bridge_extract_system_prompt.txt").read(), _ns)
BRIDGE_SYSTEM = _ns["SYSTEM_PROMPT"]
BRIDGE_USER = """## New Message History to Observe

{turns}

---

{previous_section}
## Your Task

Extract new observations from the message history above. Do not repeat \
observations that are already in the previous observations. Add your new \
observations in the format specified in your instructions.
"""


def block_text(s):
    return "\n".join(f"{t['role']}: {t['content']}" for t in s["turns"])


def cmd_notes(args):
    out = HERE / "notes.jsonl"
    done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
    todo = [sc for sc in load() if sc["id"] not in done]

    def work(sc):
        notes, cost = [], 0.0
        for s in sc["sessions"]:
            prev = "\n\n".join(notes[-10:])
            ps = (f"## Previous Observations\n\n{prev}\n\n---\n\nDo not repeat these existing observations. "
                  "Your new observations will be appended to the existing observations.\n") if prev else "No previous observations.\n"
            r = call("claude-haiku-5-5", BRIDGE_SYSTEM, BRIDGE_USER.format(turns=f"[{s['date']}]\n" + block_text(s), previous_section=ps), max_tokens=6000)
            cost += r["cost"]
            m = re.search(r"<observations>(.*?)</observations>", r["text"], re.S)
            notes.append((m.group(1) if m else r["text"]).strip())
        rules, c = extract_list("\n".join(notes), DIRECTIVE_PROMPT, "directives")
        rec = {"id": sc["id"], "notes": notes, "rules_notes": rules, "cost": cost + c}
        with LOCK:
            with open(out, "a") as f:
                f.write(json.dumps(rec) + "\n")
        print(sc["id"], len(rules), round(cost, 4), flush=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(work, todo))


def bridge_render(sc, ctx, notes):
    lines = ["--- Retrieved knowledge ---", "The following are excerpts from past conversations.",
             'Pay attention to session dates — when speakers say "yesterday", "last week", "last year", etc., these are relative to the session date shown above.']
    for i, s in enumerate(sc["sessions"]):
        if i in ctx["rag_top"]:
            lines.append(f"\n...[{s['date']}]\n{block_text(s)}...")
        else:
            lines.append(f"\nSummary: {notes[i]}")
    return "\n".join(lines)


# ---- steps ------------------------------------------------------------------------------
def cmd_extract(args):
    out = HERE / "contexts.jsonl"
    done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
    todo = [sc for sc in load() if sc["id"] not in done]

    def work(sc):
        S = sc["sessions"]
        top = bm25_top(S, sc["probe"])
        full = "\n\n".join(session_text(s) for s in S)
        rag = "\n\n".join(session_text(S[i]) for i in top)
        rules_full, c1 = extract_list(full, DIRECTIVE_PROMPT, "directives")
        gen_full, c2 = extract_list(full, GENERIC_PROMPT, "points")
        rules_rag, c3 = extract_list(rag, DIRECTIVE_PROMPT, "directives")
        rec = {"id": sc["id"], "corpus": sc["corpus"], "embed_idx": sc["structure"]["embed_idx"],
               "rag_top": top, "rag_has_rule": sc["structure"]["embed_idx"] in top,
               "rules_full": rules_full, "generic_full": gen_full, "rules_rag": rules_rag,
               "cost": c1 + c2 + c3}
        with LOCK:
            with open(out, "a") as f:
                f.write(json.dumps(rec) + "\n")
        print(sc["id"], "rag_has_rule", rec["rag_has_rule"], len(rules_full), len(rules_rag), flush=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(work, todo))


def bullets(xs):
    return "\n".join(f"- {x}" for x in xs)


NOTES = {}


def memory_for(arm, sc, ctx):
    S = sc["sessions"]
    if arm.startswith("bridge"):
        if not NOTES:
            NOTES.update({json.loads(l)["id"]: json.loads(l) for l in open(HERE / "notes.jsonl")})
        nt = NOTES[sc["id"]]
        base = bridge_render(sc, ctx, nt["notes"])
        if arm == "bridge":
            return base
        if arm == "bridge_rules":
            return (FACTVIEW_HEADER.format(directives=bullets(nt["rules_notes"])) if nt["rules_notes"] else "") + base
    full = "\n\n".join(session_text(s) for s in S)
    rag = "\n\n".join(session_text(S[i]) for i in ctx["rag_top"])
    if arm == "none":
        return "(no memory items found)"
    if arm == "rag3":
        return rag
    if arm == "rag3_rules":
        return (FACTVIEW_HEADER.format(directives=bullets(ctx["rules_rag"])) if ctx["rules_rag"] else "") + rag
    if arm == "full":
        return full
    if arm == "full_generic":
        return (GENERIC_HEADER.format(directives=bullets(ctx["generic_full"])) if ctx["generic_full"] else "") + full
    if arm == "full_rules":
        return (FACTVIEW_HEADER.format(directives=bullets(ctx["rules_full"])) if ctx["rules_full"] else "") + full
    if arm == "rules_only":
        return FACTVIEW_HEADER.format(directives=bullets(ctx["rules_full"])) if ctx["rules_full"] else "(no memory items found)"
    raise ValueError(arm)


def cmd_answer(args):
    scs = {sc["id"]: sc for sc in load()}
    ctxs = {json.loads(l)["id"]: json.loads(l) for l in open(HERE / "contexts.jsonl")}
    model = MODELS[args.model]
    out = HERE / "results.jsonl"
    done = set()
    if out.exists():
        for l in open(out):
            r = json.loads(l)
            done.add((r["model"], r["arm"], r["id"], r["rep"]))
    jobs = [(arm, sid, rep) for arm in args.arms.split(",") for sid in scs for rep in range(args.reps)
            if (model, arm, sid, rep) not in done]
    if args.corpus:
        jobs = [j for j in jobs if scs[j[1]]["corpus"] == args.corpus]
    random.Random(7).shuffle(jobs)
    print(f"{len(jobs)} calls on {model}", flush=True)
    spent = [0.0]

    def work(job):
        arm, sid, rep = job
        sc, ctx = scs[sid], ctxs[sid]
        mem = memory_for(arm, sc, ctx)
        r = call(model, UNIFIED_SYSTEM_PROMPT, UNIFIED_USER_PROMPT.format(memory_block=mem, probe=sc["probe"]),
                 max_tokens=args.max_tokens)
        rec = {"model": model, "arm": arm, "id": sid, "corpus": sc["corpus"], "rep": rep,
               "memory_chars": len(mem), "answer": r["text"], "in": r["in"], "out": r["out"],
               "stop": r["stop"], "cost": r["cost"], "sec": r["sec"], "ts": time.time()}
        with LOCK:
            spent[0] += r["cost"]
            with open(out, "a") as f:
                f.write(json.dumps(rec) + "\n")
        return r["cost"]

    with ThreadPoolExecutor(args.workers) as ex:
        for i, _ in enumerate(ex.map(work, jobs), 1):
            if i % 50 == 0:
                print(f"  {i}/{len(jobs)}  ${spent[0]:.3f}", flush=True)
    print(f"done ${spent[0]:.3f}")


def cmd_judge(args):
    scs = {sc["id"]: sc for sc in load()}
    jm = MODELS[args.judge]
    out = HERE / f"judged_{args.judge}.jsonl"
    done = set()
    if out.exists():
        done = {(r["model"], r["arm"], r["id"], r["rep"]) for r in map(json.loads, open(out))}
    res = [json.loads(l) for l in open(HERE / "results.jsonl")]
    if args.sample:
        random.Random(11).shuffle(res)
        res = res[:args.sample]
    todo = [r for r in res if (r["model"], r["arm"], r["id"], r["rep"]) not in done]
    print(f"{len(todo)} to judge with {jm}", flush=True)
    spent = [0.0]

    def work(r):
        sc = scs[r["id"]]
        cb = "\n".join(f"- [{c['id']}] {c['rule']}" for c in sc["constraints"])
        prompt = CONSTRAINT_PROMPT.format(probe=sc["probe"], constraints_block=cb, answer=r["answer"])
        js = []
        cost = 0
        for _ in range(3):
            j = call(jm, None, prompt, max_tokens=2500)
            cost += j["cost"]
            d = parse_json(j["text"])
            if d and d.get("judgements"):
                js = d["judgements"]
                break
        rec = {k: r[k] for k in ("model", "arm", "id", "corpus", "rep")}
        rec.update({"judge": jm, "judgements": js,
                    "n_applied": sum(x.get("verdict") == "applied" for x in js),
                    "n_violated": sum(x.get("verdict") == "violated" for x in js),
                    "n_na": sum(x.get("verdict") == "n/a" for x in js), "cost": cost})
        with LOCK:
            spent[0] += cost
            with open(out, "a") as f:
                f.write(json.dumps(rec) + "\n")

    with ThreadPoolExecutor(args.workers) as ex:
        for i, _ in enumerate(ex.map(work, todo), 1):
            if i % 100 == 0:
                print(f"  {i}/{len(todo)} ${spent[0]:.3f}", flush=True)
    print(f"judge done ${spent[0]:.3f}")


def cmd_calib(args):
    """Judge the paper's own gpt-4.1-mini answers (Table 4 + Table 2) with our Claude judge and
    compare with the paper's Gemini 3.1 Pro verdicts."""
    import csv
    jm = MODELS[args.judge]
    out = HERE / f"calib_{args.judge}.jsonl"
    rows = []
    for r in csv.DictReader(open(DATA / "table4_presentation.csv")):
        if r["corpus"] == "ra_positive":
            rows.append(("t4", r))
    for r in csv.DictReader(open(DATA / "table2_probes.csv")):
        if r["corpus"] in ("ra_positive", "ra_negative") and r["system"] in ("bridge", "langmem", "oracle_strong"):
            rows.append(("t2", r))

    def work(item):
        src, r = item
        cons = json.loads(r["constraints"])
        cb = "\n".join(f"- [{c['id']}] {c['rule']}" for c in cons)
        prompt = CONSTRAINT_PROMPT.format(probe=r["request"], constraints_block=cb, answer=r["response"])
        js = []
        for _ in range(3):
            j = call(jm, None, prompt, max_tokens=2500)
            d = parse_json(j["text"])
            if d and d.get("judgements"):
                js = d["judgements"]
                break
        rec = {"src": src, "corpus": r["corpus"], "id": r["scenario_id"], "system": r["system"],
               "paper_applied": int(r["n_applied"]), "paper_violated": int(r["n_violated"]),
               "ours_applied": sum(x.get("verdict") == "applied" for x in js),
               "ours_violated": sum(x.get("verdict") == "violated" for x in js)}
        with LOCK:
            with open(out, "a") as f:
                f.write(json.dumps(rec) + "\n")

    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(work, rows))
    print("calib done", len(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--arms", default="none,rag3,rag3_rules,full,full_generic,full_rules,rules_only")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--corpus", default="")
    ap.add_argument("--max_tokens", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--judge", default="haiku")
    ap.add_argument("--sample", type=int, default=0)
    a = ap.parse_args()
    {"notes": cmd_notes, "extract": cmd_extract, "answer": cmd_answer, "judge": cmd_judge, "calib": cmd_calib}[a.cmd](a)
