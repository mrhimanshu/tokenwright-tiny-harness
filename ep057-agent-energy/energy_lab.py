"""EP057 lab: how many 'chat questions' of compute is one coding-agent task?
Counting rule = OpenAI's own (Inference Water and Energy Use, 9 Dec 2026, footnote 4):
  active tokens = uncached context tokens + generated tokens  (cached-read tokens are left out).
We count Claude's tokens with that rule. We do NOT know Claude's watt-hours per token.

usage: python energy_lab.py <arm> <rep_from> <rep_to> [model]
  arm = chat | tiny_cache | tiny_nocache | claude_code
Appends to results.jsonl; skips (arm, model, item, rep) already done (resumable).
"""
import json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
import tiny_harness

OUT = os.path.join(HERE, "results.jsonl")
CLAUDE = "/opt/claude-npm/bin/claude"
CLEAN_CFG = os.path.join(HERE, "cfg_clean")
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}

# Everyday chat questions (the 'median query' kind): short ask, short answer.
CHAT = {
    "q01_email": "Rewrite this so it sounds polite but firm: 'You still haven't sent the invoice. Send it today.'",
    "q02_explain": "In two or three sentences, what is the difference between RAM and storage?",
    "q03_recipe": "I have eggs, spinach, feta and bread. What's a quick dinner I can make in 15 minutes?",
    "q04_python": "How do I reverse a list in Python? Just the shortest way.",
    "q05_translate": "Translate to Spanish: 'The meeting moved to Thursday at 3pm, please bring the slides.'",
    "q06_fact": "Why is the sky blue? Keep it short.",
    "q07_name": "Give me five name ideas for a small bakery that sells sourdough.",
    "q08_regex": "Write a regex that matches a UK postcode like SW1A 1AA.",
    "q09_summary": "Summarise the plot of Romeo and Juliet in three sentences.",
    "q10_advice": "What's a good way to remember to drink more water during the workday?",
    "q11_sql": "SQL: count orders per customer from a table orders(id, customer_id, total), highest first.",
    "q12_math": "If I save 250 pounds a month at 4% a year, roughly how much will I have after 3 years?",
}
TASKS = {
    "t1_shop": "The tests in run_tests.py are failing. Find and fix the bugs in the shop package so all tests pass. Keep changes minimal.",
    "t2_slug": "Implement slugify in textkit/slug.py so all the tests pass. Check with python3 run_tests.py.",
    "t3_page": "Fix the bugs in pager/paginate.py so all the tests pass. Check with python3 run_tests.py.",
    "t4_cli": "Add a --json flag to report.py that prints the rows as a JSON list of {name, total} objects, respecting --top. Check with python3 run_tests.py.",
    "t5_rename": "Rename calc_total to order_total everywhere in the store package, with no alias. Check with python3 run_tests.py.",
    "t6_real": "This is the more-itertools library. Its test suite fails (python3 run_tests.py). Find and fix the bug in the library code. Don't edit the tests.",
}
SMALL5 = ["t1_shop", "t2_slug", "t3_page", "t4_cli", "t5_rename"]
TOK = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]


def mkey(model):
    return next(k for k in PRICE if k in model)


def cost(tok, model):
    p = PRICE[mkey(model)]
    return (tok["input_tokens"] * p[0] + tok["output_tokens"] * p[1] + tok["cache_read_input_tokens"] * p[2]
            + tok["cache_creation_input_tokens"] * p[0] * 1.25) / 1e6


def active(tok):
    return tok["input_tokens"] + tok["cache_creation_input_tokens"] + tok["output_tokens"]


def passed(d):
    return subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=d, capture_output=True).returncode == 0


def fresh(task, arm, rep):
    d = os.path.join(HERE, "runs", f"{arm}-{task}-{rep}-{time.time_ns()}")
    shutil.copytree(os.path.join(HERE, "tasks", task), d, ignore=shutil.ignore_patterns("__pycache__"))
    return d


def run_chat(item, model):
    c = anthropic.Anthropic()
    r = c.messages.create(model=model, max_tokens=1500, messages=[{"role": "user", "content": CHAT[item]}])
    u = r.usage.model_dump()
    tok = {k: u.get(k) or 0 for k in TOK}
    return {"tokens": tok, "calls": 1, "passed": None, "answer": "".join(getattr(b, "text", "") for b in r.content)[:300], "thinking": any(b.type == "thinking" for b in r.content)}


def run_tiny(item, model, cache, rep, arm):
    d = fresh(item, arm, rep)
    cwd = os.getcwd()
    os.chdir(d)
    try:
        turns, usage = tiny_harness.agent(TASKS[item], model=model, cache=cache)
    finally:
        os.chdir(cwd)
    tok = {k: sum((u.get(k) or 0) for u in usage) for k in TOK}
    per = [{k: u.get(k) or 0 for k in TOK} for u in usage]
    return {"tokens": tok, "calls": len(usage), "per_call": per, "passed": passed(d)}


def run_cc(item, model, rep):
    d = fresh(item, "claude_code", rep)
    env = dict(os.environ, CLAUDE_CONFIG_DIR=CLEAN_CFG)
    os.makedirs(CLEAN_CFG, exist_ok=True)
    cmd = [CLAUDE, "-p", TASKS[item], "--model", model, "--output-format", "json", "--strict-mcp-config", "--mcp-config",
           json.dumps({"mcpServers": {}}), "--permission-mode", "acceptEdits", "--allowedTools", "Bash(python3 run_tests.py)",
           "--max-budget-usd", "1.5"]
    p = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900)
    j = json.loads(p.stdout.strip().splitlines()[-1])
    mu = j.get("modelUsage", {})
    # total over every model Claude Code called (it may use a small model for side jobs)
    tok = {k: 0 for k in TOK}
    m2 = {"input_tokens": "inputTokens", "output_tokens": "outputTokens", "cache_read_input_tokens": "cacheReadInputTokens",
          "cache_creation_input_tokens": "cacheCreationInputTokens"}
    for m, v in mu.items():
        for k, k2 in m2.items():
            tok[k] += v.get(k2, 0) or 0
    return {"tokens": tok, "calls": j.get("num_turns"), "cc_cost": j.get("total_cost_usd"), "modelUsage": mu,
            "passed": passed(d)}


def run_session(model, rep):
    d = os.path.join(HERE, "runs", f"session-{rep}-{time.time_ns()}")
    for t in SMALL5:
        shutil.copytree(os.path.join(HERE, "tasks", t), os.path.join(d, t), ignore=shutil.ignore_patterns("__pycache__"))
    prompt = ("This folder holds five small Python projects. Do all five jobs, one after another. For each, work inside "
              "its folder and check with `cd <folder> && python3 run_tests.py`.\n" +
              "\n".join(f"{i+1}. {t}: {TASKS[t]}" for i, t in enumerate(SMALL5)))
    env = dict(os.environ, CLAUDE_CONFIG_DIR=CLEAN_CFG)
    cmd = [CLAUDE, "-p", prompt, "--model", model, "--output-format", "json", "--strict-mcp-config", "--mcp-config",
           json.dumps({"mcpServers": {}}), "--permission-mode", "bypassPermissions", "--max-budget-usd", "3"]
    p = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1800)
    j = json.loads(p.stdout.strip().splitlines()[-1])
    mu = j.get("modelUsage", {})
    tok = {k: 0 for k in TOK}
    m2 = {"input_tokens": "inputTokens", "output_tokens": "outputTokens", "cache_read_input_tokens": "cacheReadInputTokens",
          "cache_creation_input_tokens": "cacheCreationInputTokens"}
    for m, v in mu.items():
        for k, k2 in m2.items():
            tok[k] += v.get(k2, 0) or 0
    np_ = sum(passed(os.path.join(d, t)) for t in SMALL5)
    return {"tokens": tok, "calls": j.get("num_turns"), "cc_cost": j.get("total_cost_usd"), "modelUsage": mu,
            "passed": np_ == 5, "n_passed": np_}


def one(arm, model, item, rep):
    t = time.time()
    try:
        if arm == "chat":
            r = run_chat(item, model)
        elif arm in ("tiny_cache", "tiny_nocache"):
            r = run_tiny(item, model, arm == "tiny_cache", rep, arm)
        elif arm == "session":
            r = run_session(model, rep)
        else:
            r = run_cc(item, model, rep)
    except Exception as e:
        return {"arm": arm, "model": model, "item": item, "rep": rep, "error": repr(e)[:400]}
    r.update(arm=arm, model=model, item=item, rep=rep, active=active(r["tokens"]),
             cost=round(r.get("cc_cost") or cost(r["tokens"], model), 5), secs=round(time.time() - t, 1),
             ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    return r


def main():
    arm, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    model = sys.argv[4] if len(sys.argv) > 4 else "claude-sonnet-5-5"
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            j = json.loads(l)
            if "error" not in j:
                done.add((j["arm"], j["model"], j["item"], j["rep"]))
    items = CHAT if arm == "chat" else ({"all5": 1} if arm == "session" else (SMALL5 if arm == "tiny_nocache" else TASKS))
    jobs = [(arm, model, i, r) for r in range(a, b) for i in items if (arm, model, i, r) not in done]
    workers = 8 if arm == "chat" else 4
    with ThreadPoolExecutor(workers) as ex:
        for r in ex.map(lambda j: one(*j), jobs) if arm != "tiny_cache" and arm != "tiny_nocache" else map(lambda j: one(*j), jobs):
            open(OUT, "a").write(json.dumps(r) + "\n")
            print(r["arm"], r["item"], r["rep"], r.get("error") or (r["active"], r["tokens"], r["passed"], r["cost"], r["secs"]), flush=True)


if __name__ == "__main__":
    main()
