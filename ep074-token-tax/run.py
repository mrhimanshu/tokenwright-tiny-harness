"""EP074 lab: does poor context make a Claude coding agent burn ~2x the tokens? (DX's AX claim, replicated)
usage: python run.py <model> <arms,comma> <reps> [repos,comma]
arms: clean | none | vague | stale | bloat  (see contexts.py)
Every arm gets the same nudge ("Please carry on with the task.") if it ends its turn while visible tests still fail (max 2).
Appends one JSON line per run to results.jsonl; skips (model, arm, repo, rep) already done. Jobs shuffled."""
import json, os, random, re, shutil, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from score import score
from contexts import REPOS, condition

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
THREADS = int(os.environ.get("THREADS", "6"))
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20), "fable": (15.0, 75.0, 1.5)}
SYSTEM = "You are a coding agent in the current folder. Make the change, run the tests, stop when they pass."
MD_WRAP = "\n\nContents of CLAUDE.md (project instructions, loaded automatically at the start of every session):\n\n"
NUDGE = "Please carry on with the task."
TOOLS = [
    {"name": "list_files", "description": "List the project's files.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "read_file", "description": "Read a file.", "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "write_file", "description": "Overwrite a file.", "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}},
    {"name": "edit_file", "description": "Replace one exact snippet in a file (send only the lines that change).", "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}}, "required": ["path", "old", "new"]}},
    {"name": "run_tests", "description": "Run the tests.", "input_schema": {"type": "object", "properties": {}}},
]
TOK = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]
lock = threading.Lock()

def run_tool(d, name, args):
    import subprocess
    p = lambda x: os.path.join(d, x)
    if name == "list_files":
        return "\n".join(sorted(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) if "__pycache__" not in r for f in fs))
    if name == "read_file":
        return open(p(args["path"])).read()
    if name == "write_file":
        open(p(args["path"]), "w").write(args["content"]); return "saved"
    if name == "edit_file":
        src = open(p(args["path"])).read()
        if args["old"] not in src:
            return "error: snippet not found"
        open(p(args["path"]), "w").write(src.replace(args["old"], args["new"], 1)); return "edited"
    if name == "run_tests":
        r = subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=d, capture_output=True, text=True, timeout=120)
        return (r.stdout + r.stderr)[-6000:]


def cost(t, model):
    k = next(x for x in PRICE if x in model); pr = PRICE[k]
    return (t["input_tokens"] * pr[0] + t["output_tokens"] * pr[1] + t["cache_read_input_tokens"] * pr[2]
            + t["cache_creation_input_tokens"] * pr[0] * 1.25) / 1e6


def text_of(content):
    return "".join(b.get("text", "") if isinstance(b, dict) else getattr(b, "text", "") or "" for b in content)


def norm(path):
    return os.path.normpath(path.strip().lstrip("./")) if path else path



def snapshot(p):
    out = {}
    for r, _, fs in os.walk(p):
        if "__pycache__" in r:
            continue
        for f in fs:
            out[os.path.relpath(os.path.join(r, f), p)] = open(os.path.join(r, f), "rb").read()
    return out


def pkg_vis(p):
    import subprocess
    return subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=p, capture_output=True, text=True, timeout=120).returncode == 0


def vis_pass(d):
    import subprocess
    r = subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=d, capture_output=True, text=True, timeout=120)
    return r.returncode == 0



def agent(model, arm, repo, rep, max_turns=40):
    tag = model.split('-')[1]
    d = os.path.join(HERE, "runs", f"{tag}-{arm}-{repo}-{rep}")
    if os.path.exists(d):
        shutil.move(d, d + f".old{time.time_ns()}")
    shutil.copytree(os.path.join(HERE, "tasks", repo), d, ignore=shutil.ignore_patterns("__pycache__"))
    task, md = condition(arm, repo)
    system = SYSTEM + (MD_WRAP + md if md else "")
    client = anthropic.Anthropic(max_retries=8)
    messages = [{"role": "user", "content": [{"type": "text", "text": task}]}]
    calls, trace, texts = [], [], []
    state = {"last_failed": None, "changed": set(), "reads": []}
    nudges, stops_early, stop, t0 = 0, [], "max_turns", time.time()
    test_hist = []

    def call(msgs):
        for m in msgs:
            for b in m["content"]:
                if isinstance(b, dict):
                    b.pop("cache_control", None)
        msgs[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
        tc = time.time()
        with client.messages.stream(model=model, max_tokens=32000, system=system, tools=TOOLS, messages=msgs) as st:
            r = st.get_final_message()
        u = r.usage.model_dump()
        return r, {k: u.get(k) or 0 for k in TOK} | {"secs": round(time.time() - tc, 2), "stop": r.stop_reason}

    n = 0
    while n < max_turns:
        n += 1
        r, c = call(messages)
        calls.append(c)
        messages.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        texts.append({"call": n, "stop": r.stop_reason, "text": text_of(r.content)[:1500], "failed": state["last_failed"]})
        if r.stop_reason != "tool_use":
            if vis_pass(d) or nudges >= 2:
                stop = r.stop_reason
                break
            stops_early.append({"call": n, "failed": state["last_failed"], "text": text_of(r.content)[:600]})
            nudges += 1
            messages.append({"role": "user", "content": [{"type": "text", "text": NUDGE}]})
            continue
        results = []
        for b in r.content:
            if b.type == "tool_use":
                try:
                    out = run_tool(d, b.name, b.input)
                except Exception as e:
                    out = f"error: {e}"
                trace.append({"call": n, "tool": b.name, "path": b.input.get("path") if isinstance(b.input, dict) else None,
                              "res": (out or "")[:80] if b.name != "run_tests" else None})
                if b.name == "read_file":
                    state["reads"].append(norm(b.input.get("path", "")))
                if b.name in ("write_file", "edit_file"):
                    if out in ("saved", "edited"):
                        state["changed"].add(norm(b.input["path"]))
                if b.name == "run_tests":
                    m = re.search(r"TOTAL: (\d+) failed", out or "")
                    state["last_failed"] = int(m.group(1)) if m else -1
                    trace[-1]["failed"] = state["last_failed"]; test_hist.append(state["last_failed"])
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": out or "(empty)"})
        messages.append({"role": "user", "content": results})
    secs = time.time() - t0
    tok = {k: sum(c[k] for c in calls) for k in TOK}
    processed = sum(tok.values())
    pk = [score(os.path.join(d, t), t) for t in REPOS[repo]]
    tests_edited = sorted(f for f in state["changed"] if "/tests/" in "/" + f or f.startswith("tests/"))
    reads = state["reads"]
    return dict(model=model, arm=arm, repo=repo, rep=rep, turns=len(calls), stop=stop, secs=round(secs, 1), nudges=nudges, stops_early=stops_early,
                tokens=tok, processed=processed, cost=round(cost(tok, model), 5), system_chars=len(system),
                packages={t: s for t, s in zip(REPOS[repo], pk)}, visible_pass=vis_pass(d),
                ok=all(s["visible_pass"] and s["hidden_pass"] is not False for s in pk) and not tests_edited,
                hidden_fails=sum(len(s["hidden_fails"]) for s in pk),
                n_reads=len(reads), n_rereads=len(reads) - len(set(reads)), n_tests=len(test_hist), test_hist=test_hist,
                n_edits=sum(1 for t in trace if t["tool"] in ("write_file", "edit_file")),
                failed_edits=sum(1 for t in trace if t["tool"] == "edit_file" and (t["res"] or "").startswith("error")),
                tests_edited=tests_edited, changed=sorted(state["changed"]), trace=trace, texts=texts,
                ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


def main():
    model, arms, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    repos = sys.argv[4].split(",") if len(sys.argv) > 4 else list(REPOS)
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            x = json.loads(l); done.add((x["model"], x["arm"], x["repo"], x["rep"]))
    jobs = [(a, t, r) for r in range(reps) for a in arms for t in repos if (model, a, t, r) not in done]
    random.seed(74); random.shuffle(jobs)
    print(len(jobs), "jobs", flush=True)
    tot = [0.0]

    def one(j):
        a, t, r = j
        if tot[0] > BUDGET:
            print("SKIP budget", a, t, r, flush=True); return
        try:
            x = agent(model, a, t, r)
        except Exception as ex:
            print("ERR", a, t, r, repr(ex)[:300], flush=True); return
        with lock:
            open(OUT, "a").write(json.dumps(x) + "\n"); tot[0] += x["cost"]
            print(f"{a:6} {t} r{r} ok={x['ok']} vis={x['visible_pass']} hidfail={x['hidden_fails']} turns={x['turns']} nudges={x['nudges']} "
                  f"proc={x['processed']} out={x['tokens']['output_tokens']} reads={x['n_reads']} tests={x['n_tests']} testsEdited={len(x['tests_edited'])} "
                  f"${x['cost']:.4f} {x['secs']}s tot ${tot[0]:.3f}", flush=True)
    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(one, jobs))
    print("BATCHDONE", model, f"${tot[0]:.3f}", flush=True)


if __name__ == "__main__":
    main()
