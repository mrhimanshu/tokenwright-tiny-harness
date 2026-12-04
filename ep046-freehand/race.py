"""EP046 race: Microsoft Freehand 0.1.2 vs Claude Code 2.1.336, same Claude model, same tasks, default settings.
Every run starts from a fresh copy of the task; grading restores the original tests first (no editing the tests).
Usage: ../../.venv/bin/python race.py <model> <runs> [harness,harness] [task,task] [workers]
Appends one JSON line per run to results.jsonl."""
import json, os, random, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = "/data/renders/EP046-freehand/runs"          # outside the project: no stray CLAUDE.md / AGENTS.md above it
OUT = os.path.join(HERE, "results.jsonl")
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
CLAUDE = "/opt/claude-npm/bin/claude"
FREEHAND = os.path.join(HERE, ".venv-fh/bin/freehand")
CC_CFG = os.path.join(HERE, "cc_clean_cfg")
FH_HOME = os.path.join(HERE, "fh_home")
TASKS = {
    "t1_shop": "The tests in run_tests.py are failing. Find and fix the bugs in the shop package so all tests pass. Keep changes minimal.",
    "t2_slug": "Implement slugify in textkit/slug.py so all the tests pass. Check with python3 run_tests.py.",
    "t3_page": "Fix the bugs in pager/paginate.py so all the tests pass. Check with python3 run_tests.py.",
    "t4_cli": "Add a --json flag to report.py that prints the rows as a JSON list of {name, total} objects, respecting --top. Check with python3 run_tests.py.",
    "t5_rename": "Rename calc_total to order_total everywhere in the store package, with no alias. Check with python3 run_tests.py.",
    "t6_ledger": "The ledger package has bugs and python3 run_tests.py fails. Fix the package code (not the tests) so every test passes.",
    "t7_logs": "Answer the three questions in README.md about access.log by writing answer.json. python3 run_tests.py checks it.",
    "t8_cache": "Implement TTLCache in cachekit/cache.py exactly to the spec in README.md. Check with python3 run_tests.py.",
    "t9_sweep": "python3 run_tests.py shows failures across the sweep package. Fix every bug in the package code (not the tests).",
    "t10_semver": "Implement satisfies and max_satisfying in semverlite/core.py exactly to the spec in README.md. A hidden test suite will grade it.",
}
# $ per million tokens: input, output, cache read, cache write (5 min). Same table for both harnesses.
PRICE = {"claude-haiku-5-5": (0.1, 0.5, 0.01, 0.125), "claude-sonnet-5-5": (2.0, 10.0, 0.1, 2.5),
         "claude-opus-5-5": (5.0, 25.0, 0.5, 6.25)}


def fresh(task, harness, i):
    d = os.path.join(RUNS, f"{harness}-{task}-{i}-{time.time_ns()}")
    shutil.copytree(os.path.join(HERE, "tasks", task), d, ignore=shutil.ignore_patterns("__pycache__"))
    return d


def grade(d, task):
    src = os.path.join(HERE, "tasks", task)
    hidden = os.path.join(HERE, "taskgen", "hidden", task)   # spec-only tasks: graded by tests the agent never saw
    if os.path.isdir(hidden):
        src = hidden
    shutil.rmtree(os.path.join(d, "tests"), ignore_errors=True)
    shutil.copytree(os.path.join(src, "tests"), os.path.join(d, "tests"))
    shutil.copy(os.path.join(src, "run_tests.py"), d)
    p = subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=d, capture_output=True, text=True, timeout=300)
    fails = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
    npass = sum(1 for l in p.stdout.splitlines() if l.startswith("PASS "))
    return p.returncode == 0, fails, npass


def cost(model, inp, out, cr, cw):
    a, b, c, w = PRICE.get(model, PRICE["claude-sonnet-5-5"])
    return (inp * a + out * b + cr * c + cw * w) / 1e6


def run_cc(prompt, d, model):
    env = dict(os.environ, CLAUDE_CONFIG_DIR=CC_CFG)
    cmd = [CLAUDE, "-p", prompt, "--model", model, "--output-format", "json", "--strict-mcp-config", "--mcp-config",
           json.dumps({"mcpServers": {}}), "--dangerously-skip-permissions", "--max-budget-usd", "3"]
    p = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1200)
    j = json.loads(p.stdout.strip().splitlines()[-1])
    tok = dict(inp=0, out=0, cr=0, cw=0)
    usd = 0.0
    for m, u in (j.get("modelUsage") or {}).items():
        t = dict(inp=u.get("inputTokens", 0), out=u.get("outputTokens", 0), cr=u.get("cacheReadInputTokens", 0),
                 cw=u.get("cacheCreationInputTokens", 0))
        for k in tok:
            tok[k] += t[k]
        usd += cost(m.split("[")[0], **t)
    return {"turns": j.get("num_turns"), "tok": tok, "usd": usd, "self_usd": j.get("total_cost_usd"),
            "models": list((j.get("modelUsage") or {}).keys()), "result": (j.get("result") or "")[:600]}


def run_fh(prompt, d, model):
    env = dict(os.environ, FREEHAND_HOME=FH_HOME)
    cmd = [FREEHAND, "--provider", "anthropic", "--model", model, "--json", "-p", prompt]
    p = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1200)
    ev = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
    res = next((e for e in reversed(ev) if e.get("type") == "result"), {})
    u = res.get("usage", {})
    # Freehand's input_tokens includes cached reads and cache writes
    tok = dict(inp=u.get("input_tokens", 0) - u.get("cached_tokens", 0) - u.get("cache_write_tokens", 0),
               out=u.get("output_tokens", 0), cr=u.get("cached_tokens", 0), cw=u.get("cache_write_tokens", 0))
    return {"turns": u.get("model_calls"), "tool_calls": u.get("tool_calls"), "tok": tok, "usd": cost(model, **tok),
            "self_usd": u.get("cost_usd"), "status": res.get("status"), "session": res.get("session"),
            "context_edits": sum(1 for e in ev if e.get("type") == "context_edit"), "exit": p.returncode,
            "result": (res.get("summary") or p.stderr[-400:])[:600]}


def one(job):
    harness, task, i, model = job
    d = fresh(task, harness, i)
    t = time.time()
    try:
        r = (run_cc if harness == "claude_code" else run_fh)(TASKS[task], d, model)
    except Exception as e:
        r = {"error": repr(e)[:400]}
    r["secs"] = round(time.time() - t, 1)
    ok, fails, npass = grade(d, task)
    r.update(harness=harness, task=task, run=i, model=model, passed=ok, fails=fails, tests_passed=npass,
             tests_total=npass + len(fails), dir=d,
             at=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(OUT, "a") as f:
        f.write(json.dumps(r) + "\n")
    print(f"{harness:12} {task:10} {i} {model:18} {'pass' if ok else 'FAIL'} ${r.get('usd', 0):.4f} "
          f"turns={r.get('turns')} {r['secs']}s {r.get('error', '')}", flush=True)
    return r


def main():
    model, runs = sys.argv[1], int(sys.argv[2])
    harnesses = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else ["claude_code", "freehand"]
    tasks = sys.argv[4].split(",") if len(sys.argv) > 4 and sys.argv[4] else list(TASKS)
    workers = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    os.makedirs(RUNS, exist_ok=True); os.makedirs(CC_CFG, exist_ok=True); os.makedirs(FH_HOME, exist_ok=True)
    jobs = [(h, t, i, model) for i in range(runs) for t in tasks for h in harnesses]
    random.Random(46).shuffle(jobs)   # pair and shuffle arms so server load hits both equally
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, jobs))


if __name__ == "__main__":
    main()
