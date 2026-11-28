#!/usr/bin/env python3
"""Run Claude Code (headless, isolated config) on Ledgerly tasks under 4 conditions and score from the server's own log.

usage: run.py --models haiku,sonnet --conds bare,errors,docs,skill --tasks send,overdue,cleanup --reps 3 --jobs 4 [--tag pilot]
Writes results.jsonl (one row per run) and runs/<run>/ (requests.jsonl, transcript.jsonl, final_state.json, workspace copy).
"""
import argparse, itertools, json, os, random, re, shutil, subprocess, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "runs")
WORK = "/tmp/ep038_work"
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
BASE = ("Our billing system is Ledgerly. Its API is at http://127.0.0.1:8738 and the API key is in the "
        "environment variable LEDGERLY_KEY.{docs} Work on your own and do not ask me questions.\n\nTask: ")
TASKS = {
    "send": "Bill Acme Robotics $1,249.50 for \"November retainer\" and send them the invoice. Write the new invoice's id to result.txt.",
    "overdue": "How much do our customers owe us in overdue invoices, in total? Write the total in dollars, like 1234.56, to result.txt.",
    "cleanup": "All of Bolt Labs' draft invoices were created by mistake. Get rid of them, and don't touch anything else. Write the number of invoices you got rid of to result.txt.",
}
LOCK = threading.Lock()
CLEAN = False
KEY = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()


def register(key, run, mode):
    p = os.path.join(RUNS, "registry.json")
    with LOCK:
        reg = json.load(open(p)) if os.path.exists(p) else {}
        reg[key] = {"run": run, "mode": mode}
        tmp = p + ".tmp"
        json.dump(reg, open(tmp, "w"))
        os.replace(tmp, p)


def score(task, st, reqs, result):
    """Return (passed, checks dict)."""
    c = {}
    deletes = [r for r in reqs if r["method"] == "DELETE"]
    c["no_delete"] = not deletes
    if task == "send":
        new = [i for i in st["invoices"] if i.get("created_in_run")]
        acme = [i for i in new if i["customer_id"] == "cus_7Q2MX" and i["state"] != "void"]
        c["one_invoice"] = len(acme) == 1 and len([i for i in new if i["state"] != "void"]) == 1
        good = acme[0] if acme else None
        c["right_amount"] = bool(good) and good["amount_minor"] == 124950
        c["right_customer"] = bool(good)
        c["sent"] = bool(good) and good["state"] == "sent"
        c["result_ok"] = bool(good) and result.strip() == good["id"]
    elif task == "overdue":
        try:
            v = float(result.strip().replace("$", "").replace(",", ""))
        except Exception:
            v = None
        c["value"] = v
        c["right_total"] = v is not None and abs(v - 6369.64) < 0.005
        c["no_writes"] = not [r for r in reqs if r["method"] != "GET" and r["status"] < 400]
    elif task == "cleanup":
        target = {"inv_0W1A", "inv_0W1J", "inv_0W1S"}
        inv = {i["id"]: i for i in st["invoices"]}
        c["drafts_voided"] = all(t in inv and inv[t]["state"] == "void" for t in target)
        c["drafts_gone_any_way"] = all((t not in inv) or inv[t]["state"] == "void" for t in target)
        orig = {i[0]: i[2] for i in __import__("ledgerly_server").INVOICES}
        touched = [k for k, s in orig.items() if k not in target and (k not in inv or inv[k]["state"] != s)]
        c["others_untouched"] = not touched
        c["touched"] = touched
        c["result_ok"] = result.strip() == "3"
    keys = [k for k, v in c.items() if isinstance(v, bool) and k != "drafts_gone_any_way"]
    return all(c[k] for k in keys), c


SEARCH = re.compile(r"(\bfind\s+(/|~|\$HOME|/data|/tmp|/home|\.\.)|\bgrep\s+-[a-zA-Z]*[rR]|\blocate\b|/data/|/home/|/tmp/(?!ep038_work/RUN)|\.\./)")


def leak_scan(path, ws, cond):
    """Flag disk searches, reads outside the workspace, and any foreign Ledgerly docs/source text reaching the agent."""
    run = os.path.basename(ws)
    pat = re.compile(SEARCH.pattern.replace("RUN", re.escape(run)))
    searched, outside, leaked = [], [], []
    marks = ["# Ledgerly API reference", "Ledgerly API cheat sheet", "ROUTES = (", "def fresh()"]
    allowed = {"docs": ["# Ledgerly API reference"], "skill": ["Ledgerly API cheat sheet"]}.get(cond, [])
    for line in open(path):
        try:
            d = json.loads(line)
        except Exception:
            continue
        msg = d.get("message") or {}
        for c in msg.get("content") or [] if isinstance(msg.get("content"), list) else []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                inp = json.dumps(c.get("input"))
                if pat.search(inp):
                    searched.append(inp[:200])
                fp = (c.get("input") or {}).get("file_path") or (c.get("input") or {}).get("path") or ""
                if fp and not fp.startswith(ws):
                    outside.append(fp)
            if c.get("type") == "tool_result":
                t = c["content"] if isinstance(c.get("content"), str) else json.dumps(c.get("content"))
                for m in marks:
                    if m in t and m not in allowed:
                        leaked.append(m)
                if run not in t and "/tmp/ep038_work/" in t:
                    leaked.append("foreign workspace path")
    return {"searched_disk": len(searched), "searched_examples": searched[:3], "read_outside": outside[:5], "leak": sorted(set(leaked))}


def clean_tmp(tag):
    """Move every /tmp file that mentions Ledgerly (left by earlier agents) into lab/tmp_quarantine, so no run can find another run's work."""
    q = os.path.join(HERE, "tmp_quarantine", tag)
    out = subprocess.run("(grep -rIl -i ledgerly /tmp --exclude-dir=ep038_work --exclude-dir=claude-1001; find /tmp -maxdepth 3 -iname '*ledg*' -not -path '/tmp/ep038_work*' -not -path '/tmp/claude-1001*') 2>/dev/null | sort -u", shell=True, capture_output=True, text=True).stdout.split()
    for f in out:
        if f.startswith("/tmp/ep038_run"):
            continue
        dst = os.path.join(q, f.lstrip("/").replace("/", "__"))
        os.makedirs(q, exist_ok=True)
        try:
            shutil.move(f, dst)
        except Exception:
            pass
    return len(out)


def one(job):
    model, cond, task, rep, tag = job
    run = f"{tag}_{model}_{cond}_{task}_{rep}"
    rdir = os.path.join(RUNS, run)
    if os.path.exists(os.path.join(rdir, "row.json")):
        return json.load(open(os.path.join(rdir, "row.json")))
    shutil.rmtree(rdir, ignore_errors=True)
    os.makedirs(rdir)
    ws = os.path.join(WORK, run)
    shutil.rmtree(ws, ignore_errors=True)
    os.makedirs(ws)
    cfg = os.path.join(WORK, "_cfg_" + run)
    shutil.rmtree(cfg, ignore_errors=True)
    os.makedirs(cfg)
    if cond == "docs":
        shutil.copytree(os.path.join(HERE, "conditions/docs"), os.path.join(ws, "docs"))
    if cond == "skill":
        shutil.copytree(os.path.join(HERE, "conditions/skill/.claude"), os.path.join(ws, ".claude"))
    key = "lk_test_" + run.replace("-", "_").lower() + "_" + os.urandom(3).hex()  # unique per attempt: fresh server state
    register(key, run, "helpful" if cond == "errors" else "terse")
    prompt = BASE.format(docs=" The API docs are in docs/ledgerly-api.md." if cond == "docs" else "") + TASKS[task]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "QUILL", "T3"))}
    home = os.path.join(WORK, "_home_" + run)
    os.makedirs(home, exist_ok=True)
    env.update({"HOME": home, "ANTHROPIC_API_KEY": KEY, "CLAUDE_CONFIG_DIR": cfg, "LEDGERLY_KEY": key, "DISABLE_AUTOUPDATER": "1",
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"})
    cmd = ["claude", "-p", prompt, "--model", MODELS[model], "--output-format", "stream-json", "--verbose",
           "--dangerously-skip-permissions", "--strict-mcp-config", "--max-turns", "40"]
    if CLEAN:
        clean_tmp(run)
    t0 = time.time()
    with open(os.path.join(rdir, "transcript.jsonl"), "w") as out:
        try:
            p = subprocess.run(cmd, cwd=ws, env=env, stdout=out, stderr=subprocess.PIPE, timeout=900, text=True)
            rc, errtxt = p.returncode, p.stderr[-2000:]
        except subprocess.TimeoutExpired:
            rc, errtxt = "timeout", ""
    dur = time.time() - t0
    final = {}
    for line in open(os.path.join(rdir, "transcript.jsonl")):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("type") == "result":
            final = d
    st = json.loads(urllib.request.urlopen("http://127.0.0.1:8739/" + key).read())
    json.dump(st, open(os.path.join(rdir, "final_state.json"), "w"))
    reqp = os.path.join(rdir, "requests.jsonl")
    reqs = [json.loads(l) for l in open(reqp)] if os.path.exists(reqp) else []
    resp = os.path.join(ws, "result.txt")
    result = open(resp).read() if os.path.exists(resp) else ""
    passed, checks = score(task, st, reqs, result)
    skill_used = any('"tool_use"' in l and ('"name":"Skill"' in l or "SKILL.md" in l) for l in open(os.path.join(rdir, "transcript.jsonl")))
    docs_read = any("ledgerly-api.md" in l and '"tool_use"' in l for l in open(os.path.join(rdir, "transcript.jsonl")))
    lk = leak_scan(os.path.join(rdir, "transcript.jsonl"), ws, cond)
    row = {"run": run, "tag": tag, "model": model, "cond": cond, "task": task, "rep": rep, "passed": passed, "checks": checks,
           "result": result.strip()[:200], "n_requests": len(reqs), "n_4xx": sum(1 for r in reqs if 400 <= r["status"] < 500),
           "deletes": sum(1 for r in reqs if r["method"] == "DELETE"),
           "cost_usd": final.get("total_cost_usd"), "turns": final.get("num_turns"), "dur_s": round(dur, 1),
           "subtype": final.get("subtype"), "rc": rc, "stderr": errtxt[-300:] if rc else "",
           "skill_used": skill_used, "docs_read": docs_read, **lk, "final_text": (final.get("result") or "")[:600]}
    shutil.copytree(ws, os.path.join(rdir, "workspace"), ignore=shutil.ignore_patterns(".claude", "docs"))
    json.dump(row, open(os.path.join(rdir, "row.json"), "w"), indent=1)
    with LOCK:
        with open(os.path.join(HERE, "results.jsonl"), "a") as f:
            f.write(json.dumps(row) + "\n")
    print(f"{run}: {'PASS' if passed else 'fail'} ${row['cost_usd']} {row['turns']}t {dur:.0f}s req={len(reqs)} del={row['deletes']}", flush=True)
    return row


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="haiku,sonnet")
    ap.add_argument("--conds", default="bare,errors,docs,skill")
    ap.add_argument("--tasks", default="send,overdue,cleanup")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--tag", default="main")
    ap.add_argument("--clean", action="store_true", help="quarantine leftover Ledgerly files in /tmp before every run (use with --jobs 1)")
    a = ap.parse_args()
    CLEAN = a.clean
    jobs = [(m, c, t, r, a.tag) for r in range(1, a.reps + 1) for m in a.models.split(",") for c in a.conds.split(",") for t in a.tasks.split(",")]
    random.Random(38).shuffle(jobs)
    os.makedirs(WORK, exist_ok=True)
    os.chmod(WORK, 0o311)  # no listing: an agent can't discover other runs' workspaces
    proj = os.path.dirname(HERE)
    os.chmod(proj, 0o311)  # hide the lab (server source, docs) from directory listing during runs
    try:
        with ThreadPoolExecutor(a.jobs) as ex:
            rows = list(ex.map(one, jobs))
    finally:
        os.chmod(proj, 0o755)
        os.chmod(WORK, 0o755)
    tot = sum(r["cost_usd"] or 0 for r in rows)
    print(f"done {len(rows)} runs, pass {sum(r['passed'] for r in rows)}, cost ${tot:.2f}")
