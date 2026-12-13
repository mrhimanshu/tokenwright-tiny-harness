"""EP063 lab: does LOW reasoning effort save tokens in an agent loop, or backfire (Qwen4 model card warning)?
usage: python run.py <model> <efforts,comma> <reps> [tasks,comma]
Tiny coding-agent harness (EP057's: list/read/write/edit/run_tests), Claude 5.5, output_config.effort.
Appends one JSON line per run to results.jsonl; skips (model, effort, task, rep) already done. Jobs shuffled (arms interleaved)."""
import json, os, random, shutil, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from score import score

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}  # same table as EP057/EP062
SYSTEM = "You are a coding agent in the current folder. Make the change, run the tests, stop when they pass."
TASKS = {
    "t1_shop": "The tests in run_tests.py are failing. Find and fix the bugs in the shop package so all tests pass. Keep changes minimal.",
    "t2_slug": "Implement slugify in textkit/slug.py so all the tests pass. Check with python3 run_tests.py.",
    "t3_page": "Fix the bugs in pager/paginate.py so all the tests pass. Check with python3 run_tests.py.",
    "t4_cli": "Add a --json flag to report.py that prints the rows as a JSON list of {name, total} objects, respecting --top. Check with python3 run_tests.py.",
    "t5_rename": "Rename calc_total to order_total everywhere in the store package, with no alias. Check with python3 run_tests.py.",
    "h1_split": "The billing package has bugs. Make it do what its docstrings say, so all the tests pass. Check with python3 run_tests.py.",
    "h2_cache": "The cachekit package has bugs. Make TTLCache do what its docstrings say, so all the tests pass. Check with python3 run_tests.py.",
    "h3_calc": "The calc package has bugs. Make evaluate() follow the rules in its docstring, so all the tests pass. Check with python3 run_tests.py.",
    "h4_semver": "The versions package has bugs. Make it follow the rules in its docstring, so all the tests pass. Check with python3 run_tests.py.",
    "h5_csv": "The csvlite package has bugs. Make parse() and write() follow the rules in the module docstring, so all the tests pass. Check with python3 run_tests.py.",
    "h6_bizday": "The workdays package has bugs. Make Calendar follow the rules in the module docstring, so all the tests pass. Check with python3 run_tests.py.",
}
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
        return "\n".join(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) if "__pycache__" not in r for f in fs)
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
        r = subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=d, capture_output=True, text=True, timeout=60)
        return (r.stdout + r.stderr)[-3000:]


def cost(t, model):
    k = next(x for x in PRICE if x in model); pr = PRICE[k]
    return (t["input_tokens"] * pr[0] + t["output_tokens"] * pr[1] + t["cache_read_input_tokens"] * pr[2]
            + t["cache_creation_input_tokens"] * pr[0] * 1.25) / 1e6


def agent(model, effort, task, rep, max_turns=30):
    d = os.path.join(HERE, "runs", f"{model.split('-')[1]}-{effort}-{task}-{rep}" + os.environ.get("TAG", ""))
    if os.path.exists(d):
        shutil.move(d, d + f".old{time.time_ns()}")
    shutil.copytree(os.path.join(HERE, "tasks", task), d, ignore=shutil.ignore_patterns("__pycache__"))
    client = anthropic.Anthropic(max_retries=8)
    messages = [{"role": "user", "content": [{"type": "text", "text": TASKS[task]}]}]
    calls, test_runs, tools_used, thinking_calls = [], [], {}, 0
    stop, t0 = "max_turns", time.time()
    for turn in range(1, max_turns + 1):
        for m in messages:
            for b in m["content"]:
                if isinstance(b, dict):
                    b.pop("cache_control", None)
        messages[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
        tc = time.time()
        with client.messages.stream(model=model, max_tokens=int(os.environ.get("MAXTOK", "32000")), system=SYSTEM, tools=TOOLS, messages=messages,
                                    output_config={"effort": effort}) as st:
            r = st.get_final_message()
        u = r.usage.model_dump()
        calls.append({k: u.get(k) or 0 for k in TOK} | {"secs": round(time.time() - tc, 2), "stop": r.stop_reason})
        if any(b.type == "thinking" for b in r.content):
            thinking_calls += 1
        messages.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        if r.stop_reason != "tool_use":
            stop = r.stop_reason
            break
        results = []
        for b in r.content:
            if b.type == "tool_use":
                tools_used[b.name] = tools_used.get(b.name, 0) + 1
                try:
                    out = run_tool(d, b.name, b.input)
                except Exception as e:
                    out = f"error: {e}"
                if b.name == "run_tests":
                    test_runs.append("0 failed" in out)
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": out or "(empty)"})
        messages.append({"role": "user", "content": results})
    secs = time.time() - t0
    tok = {k: sum(c[k] for c in calls) for k in TOK}
    sc = score(d, task)
    final_text = "".join(b.get("text", "") for b in messages[-1]["content"] if isinstance(b, dict)) if messages[-1]["role"] == "assistant" else ""
    return dict(max_tokens=int(os.environ.get("MAXTOK", "32000")), model=model, effort=effort, task=task, rep=rep, turns=len(calls), stop=stop, secs=round(secs, 1),
                tokens=tok, cost=round(cost(tok, model), 5), test_runs=len(test_runs), failed_test_runs=sum(1 for x in test_runs if not x),
                tools=tools_used, thinking_calls=thinking_calls, calls=calls, final_text=final_text[:400], **sc,
                ok=sc["visible_pass"] and (sc["hidden_pass"] is not False), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


def main():
    model, efforts, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    tasks = sys.argv[4].split(",") if len(sys.argv) > 4 else list(TASKS)
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            x = json.loads(l); done.add((x["model"], x["effort"], x["task"], x["rep"]))
    jobs = [(e, t, r) for r in range(reps) for e in efforts for t in tasks if (model, e, t, r) not in done]
    random.seed(63); random.shuffle(jobs)
    print(len(jobs), "jobs", flush=True)
    tot = [0.0]

    def one(j):
        e, t, r = j
        if tot[0] > BUDGET:
            print("SKIP budget", e, t, r, flush=True); return
        try:
            x = agent(model, e, t, r)
        except Exception as ex:
            print("ERR", e, t, r, str(ex)[:200], flush=True); return
        with lock:
            open(OUT, "a").write(json.dumps(x) + "\n"); tot[0] += x["cost"]
            print(f"{e:6} {t:10} r{r} ok={x['ok']} vis={x['visible_pass']} hid={x['hidden_pass']} turns={x['turns']} out={x['tokens']['output_tokens']} ${x['cost']:.4f} {x['secs']}s  tot ${tot[0]:.3f}", flush=True)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(one, jobs))
    print("BATCHDONE", model, f"${tot[0]:.3f}", flush=True)


if __name__ == "__main__":
    main()
