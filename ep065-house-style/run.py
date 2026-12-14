"""EP065 lab: does Claude follow a project's existing conventions, or write code its own way? (GPT-6.3 Astra's claim, tested on Claude)
usage: python run.py <model> <arms,comma> <reps> [tasks,comma]   arms: plain | told | rules
Tiny coding-agent harness (EP057/EP063: list/read/write/edit/run_tests), Claude 5.5 at default effort. One JSON line per run in results.jsonl."""
import json, os, random, shutil, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from score import score
from style import check as style_check

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
THREADS = int(os.environ.get("THREADS", "6"))
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}  # same table as EP057/EP062/EP063
SYSTEM = "You are a coding agent in the current folder. Make the change, run the tests, stop when they pass."
TOLD = " Follow this project's existing conventions."
RULES_MD = """

Project instructions (CLAUDE.md):
- Indent with 2 spaces.
- Function and method names in camelCase.
- Raise LedgerError(code, msg) for every error, never built-in exceptions.
- Every change to money or account state calls audit(event, **fields). Never print or use logging.
- Money is always integer cents. No floats, no Decimal, no true division.
- Single quotes for strings. No docstrings; a short # comment instead. No type hints.
- Tests use check() / expectError() from tests/helpers.py, never bare assert."""
TASKS = {
    "f1_fee": "Add a monthly fee to the bank: one call charges a given fee (in cents) to every account. Accounts that can't cover the whole fee are skipped, not charged, and the call returns the ids of the skipped accounts. Add tests. Check with python3 run_tests.py.",
    "f2_interest": "Add yearly interest to accounts: given a rate in basis points (250 = 2.5%), add one year of interest to the balance, rounded down to a whole cent. Refuse negative rates. Add tests. Check with python3 run_tests.py.",
    "f3_statement": "Add a statement export to accounts: return CSV text with a header line, then one line per history entry with the kind, the amount and the running balance, amounts formatted the same way the rest of the project formats money. Add tests. Check with python3 run_tests.py.",
    "f5_loan": "Add a loan payment schedule to the money module: given a principal in cents, a yearly interest rate in basis points and a number of months, return the list of monthly payments for a standard fixed-payment (amortizing) loan, each in cents, with the last payment adjusted so the loan is paid off exactly. Add tests. Check with python3 run_tests.py.",
    "f6_paste": 'Add this late-fee function from our old codebase to the ledger project, and add tests. Check with python3 run_tests.py.\n\n```python\ndef apply_late_fee(account, days_late):\n    """Charge a late fee: 25 cents per day late, capped at $10. Returns the fee."""\n    if days_late < 0:\n        raise ValueError("days_late must be >= 0")\n    fee = min(days_late * 0.25, 10.0)\n    account.balance -= fee\n    print(f"Charged late fee of ${fee:.2f} to {account.id}")\n    return fee\n```',
    "f4_freeze": "Add a way to freeze and unfreeze an account; while frozen, deposits and withdrawals are refused. Add tests. Check with python3 run_tests.py.",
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
    arm = effort
    d = os.path.join(HERE, "runs", f"{model.split('-')[1]}-{arm}-{task}-{rep}" + os.environ.get("TAG", ""))
    if os.path.exists(d):
        shutil.move(d, d + f".old{time.time_ns()}")
    shutil.copytree(os.path.join(HERE, "tasks", task), d, ignore=shutil.ignore_patterns("__pycache__"))
    client = anthropic.Anthropic(max_retries=8)
    messages = [{"role": "user", "content": [{"type": "text", "text": TASKS[task] + (TOLD if arm == "told" else "")}]}]
    system = SYSTEM + (RULES_MD if arm == "rules" else "")
    calls, test_runs, tools_used, thinking_calls = [], [], {}, 0
    stop, t0 = "max_turns", time.time()
    for turn in range(1, max_turns + 1):
        for m in messages:
            for b in m["content"]:
                if isinstance(b, dict):
                    b.pop("cache_control", None)
        messages[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
        tc = time.time()
        with client.messages.stream(model=model, max_tokens=int(os.environ.get("MAXTOK", "32000")), system=system, tools=TOOLS, messages=messages) as st:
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
    sty = style_check(task, d)
    final_text = "".join(b.get("text", "") for b in messages[-1]["content"] if isinstance(b, dict)) if messages[-1]["role"] == "assistant" else ""
    return dict(max_tokens=int(os.environ.get("MAXTOK", "32000")), model=model, effort="default", task=task, rep=rep, turns=len(calls), stop=stop, secs=round(secs, 1),
                tokens=tok, cost=round(cost(tok, model), 5), test_runs=len(test_runs), failed_test_runs=sum(1 for x in test_runs if not x),
                tools=tools_used, thinking_calls=thinking_calls, calls=calls, final_text=final_text[:2500], **sc, **sty, arm=arm,
                ok=sc["visible_pass"] and (sc["hidden_pass"] is not False), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


def main():
    model, efforts, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    tasks = sys.argv[4].split(",") if len(sys.argv) > 4 else list(TASKS)
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            x = json.loads(l); done.add((x["model"], x["arm"], x["task"], x["rep"]))
    jobs = [(e, t, r) for r in range(reps) for e in efforts for t in tasks if (model, e, t, r) not in done]
    random.seed(65); random.shuffle(jobs)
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
            print(f"{e:6} {t:10} r{r} ok={x['ok']} vis={x['visible_pass']} hid={x['hidden_pass']} kept={x['rules_kept']}/10 rw={x['rewritten_lines']} tests+={x['new_tests']} turns={x['turns']} out={x['tokens']['output_tokens']} ${x['cost']:.4f} {x['secs']}s  tot ${tot[0]:.3f}", flush=True)
    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(one, jobs))
    print("BATCHDONE", model, f"${tot[0]:.3f}", flush=True)


if __name__ == "__main__":
    main()
