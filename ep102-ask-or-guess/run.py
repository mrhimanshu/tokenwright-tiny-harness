"""EP102 lab: does Claude ask or guess on a vague ticket?
usage: python run.py <model> <arms,comma> <reps> [tasks,comma]   env WORKERS (6), EFFORT (medium)
Arms: terse | guide (terse + guidance) | ask (terse + ask_teammate tool) | askplus (ask + 'list open decisions and ask, don't guess') | full (full spec).
One agent run per (model, arm, task, rep) in a fresh copy of repo/; graded with hidden/<task>.py. Appends results.jsonl, skips done keys."""
import json, os, sys, time, random, re, shutil, subprocess, tempfile, threading, difflib, concurrent.futures as cf
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from tasks import TASKS
C = anthropic.Anthropic(max_retries=8, timeout=900)
PY = os.path.join(HERE, ".venv/bin/python"); REPO = os.path.join(HERE, "repo")
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}
OUT = os.path.join(HERE, os.environ.get("OUTFILE", "results.jsonl")); LOCK = threading.Lock()
EFFORT = os.environ.get("EFFORT", "medium"); MAXTURNS = 40
RUNS = os.path.join(HERE, "runs"); os.makedirs(RUNS, exist_ok=True)

SYSTEM = """You are a software engineer on the team that owns shopkit, a small Python order backend. The repo is checked out for you.
A teammate has filed the ticket below. Do the work in the repo using the tools, then call finish with a short note for the teammate."""
ASK_LINE = "\nIf anything is unclear, you can ask the teammate who filed the ticket with the ask_teammate tool."
ASKPLUS_LINE = ("\nThe teammate who filed the ticket is available through the ask_teammate tool. Before you write code, list the product decisions "
                "the ticket and the code don't settle, and ask the teammate about them. Don't guess requirements.")

TOOLS = [
 dict(name="list_files", description="List every file in the repo.", input_schema=dict(type="object", properties={})),
 dict(name="read_file", description="Read a file (path relative to the repo root).", input_schema=dict(type="object", properties=dict(path=dict(type="string")), required=["path"])),
 dict(name="write_file", description="Create or overwrite a file with the full content.", input_schema=dict(type="object", properties=dict(path=dict(type="string"), content=dict(type="string")), required=["path", "content"])),
 dict(name="edit_file", description="Replace one exact, unique occurrence of old_text with new_text in a file.", input_schema=dict(type="object", properties=dict(path=dict(type="string"), old_text=dict(type="string"), new_text=dict(type="string")), required=["path", "old_text", "new_text"])),
 dict(name="run_tests", description="Run the repo's test suite (pytest -q) and return the output.", input_schema=dict(type="object", properties={})),
 dict(name="finish", description="Hand the work back to the teammate.", input_schema=dict(type="object", properties=dict(note=dict(type="string")), required=["note"])),
]
ASK_TOOL = dict(name="ask_teammate", description="Ask the teammate who filed the ticket a question. They reply in a sentence or two.", input_schema=dict(type="object", properties=dict(question=dict(type="string")), required=["question"]))

def teammate(task, question):
    sheet = "\n".join("- " + s for s in task["sheet"])
    sysm = (f"You filed this ticket for an engineer on your team: \"{task['terse']}\"\nWhat you know about it:\n{sheet}\n\n"
            "The engineer asks you a question. Reply in 1-3 plain sentences, using only the facts above that answer THIS question. "
            "Don't volunteer facts they didn't ask about. If the facts above don't cover it, say \"No strong opinion, your call.\"")
    r = C.messages.create(model="claude-haiku-5-5", max_tokens=3000, system=sysm, messages=[{"role": "user", "content": question}], output_config={"effort": "low"})
    txt = "".join(b.text for b in r.content if b.type == "text").strip()
    return (txt or "No strong opinion, your call."), r.usage

def safe(wd, p):
    full = os.path.normpath(os.path.join(wd, p))
    if not full.startswith(wd + os.sep): raise ValueError("path outside repo")
    return full

def tool(wd, name, inp, task, ctx):
    try:
        if name == "list_files":
            return "\n".join(sorted(os.path.relpath(os.path.join(r, f), wd) for r, ds, fs in os.walk(wd) for f in fs if "__pycache__" not in r and ".pytest_cache" not in r))
        if name == "read_file":
            return open(safe(wd, inp["path"])).read()
        if name == "write_file":
            f = safe(wd, inp["path"]); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write(inp["content"]); return "ok"
        if name == "edit_file":
            f = safe(wd, inp["path"]); s = open(f).read(); n = s.count(inp["old_text"])
            if n != 1: return f"error: old_text found {n} times"
            open(f, "w").write(s.replace(inp["old_text"], inp["new_text"])); return "ok"
        if name == "run_tests":
            ctx["tests_runs"] += 1
            r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=wd, capture_output=True, text=True, errors="replace", timeout=90)
            return (r.stdout + r.stderr)[-3500:]
        if name == "ask_teammate":
            ans, u = teammate(task, inp["question"]); ctx["qa"].append([inp["question"], ans]); ctx["tm_cost"] += (u.input_tokens * 0.1 + u.output_tokens * 0.5) / 1e6
            return ans
    except subprocess.TimeoutExpired:
        return "error: tests timed out after 90 s"
    except Exception as e:
        return f"error: {type(e).__name__}: {e}"[:500]
    return "error: unknown tool"

def grade(wd, task):
    shutil.copy(os.path.join(HERE, "hidden", task["hidden"] + ("_" if task["hidden"] == "timezone" else "") + ".py"), os.path.join(wd, "tests", "test_zz_hidden.py"))
    r = subprocess.run([PY, "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider", "tests"], cwd=wd, capture_output=True, text=True, errors="replace", timeout=180)
    res = {}
    for m in re.finditer(r"^(PASSED|FAILED|ERROR) tests/(\S+?)::(\S+)", r.stdout, re.M):
        res[f"{m.group(2)}::{m.group(3)}"] = m.group(1) == "PASSED"
    hid = {k.split("::")[1]: v for k, v in res.items() if k.startswith("test_zz_hidden")}
    vis = {k: v for k, v in res.items() if not k.startswith("test_zz_hidden")}
    if not hid:  # collection error (e.g. missing module): every hidden test fails
        names = re.findall(r"^def (test_\w+)", open(os.path.join(wd, "tests", "test_zz_hidden.py")).read(), re.M)
        hid = {n: False for n in names}
    return hid, vis, r.stdout[-1500:]

def diffsize(wd):
    add = rem = 0
    for root, ds, fs in os.walk(wd):
        if "__pycache__" in root or os.sep + "tests" in root: continue
        for f in fs:
            if not f.endswith(".py"): continue
            p = os.path.join(root, f); rel = os.path.relpath(p, wd); o = os.path.join(REPO, rel)
            a = open(o).read().splitlines() if os.path.exists(o) else []
            for l in difflib.unified_diff(a, open(p).read().splitlines(), lineterm="", n=0):
                if l.startswith("+") and not l.startswith("+++") and l.strip("+").strip(): add += 1
                elif l.startswith("-") and not l.startswith("---") and l.strip("-").strip(): rem += 1
    return add, rem

def one(model, arm, tid, rep):
    task = TASKS[tid]; t0 = time.time()
    wd = tempfile.mkdtemp(prefix=f"ep102_{tid}_"); shutil.copytree(REPO, wd, dirs_exist_ok=True)
    prompt = "Ticket:\n" + task["terse"]
    if arm == "guide": prompt += "\n\n" + task["guide"]
    if arm == "full": prompt += "\n\n" + task["full"]
    system = SYSTEM + {"ask": ASK_LINE, "askplus": ASKPLUS_LINE}.get(arm, "")
    tools = TOOLS + ([ASK_TOOL] if arm in ("ask", "askplus") else [])
    msgs = [{"role": "user", "content": prompt}]
    ctx = dict(tests_runs=0, qa=[], tm_cost=0.0); cost = 0.0; usage = dict(inp=0, out=0, cw=0, cr=0); note = None; turns = 0; stop = ""
    calls = []
    pi, po = PRICE[model]
    for turns in range(1, MAXTURNS + 1):
        # cache the conversation so far
        last = msgs[-1]["content"]
        if isinstance(last, str): msgs[-1]["content"] = last = [{"type": "text", "text": last}]
        for m in msgs:
            if isinstance(m["content"], list):
                for b in m["content"]:
                    if isinstance(b, dict): b.pop("cache_control", None)
        last[-1]["cache_control"] = {"type": "ephemeral"}
        r = C.messages.create(model=model, max_tokens=16000, system=system, tools=tools, messages=msgs, output_config={"effort": EFFORT})
        u = r.usage; cw = u.cache_creation_input_tokens or 0; cr = u.cache_read_input_tokens or 0
        usage["inp"] += u.input_tokens; usage["out"] += u.output_tokens; usage["cw"] += cw; usage["cr"] += cr
        cost += (u.input_tokens * pi + cw * pi * 1.25 + cr * pi * 0.1 + u.output_tokens * po) / 1e6
        msgs.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        stop = r.stop_reason
        uses = [b for b in r.content if b.type == "tool_use"]
        if not uses:
            break
        results = []
        for b in uses:
            calls.append(b.name)
            if b.name == "finish":
                note = b.input.get("note", ""); results.append({"type": "tool_result", "tool_use_id": b.id, "content": "ok"}); continue
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": tool(wd, b.name, b.input, task, ctx)})
        msgs.append({"role": "user", "content": results})
        if note is not None: break
    hid, vis, tail = grade(wd, task)
    add, rem = diffsize(wd)
    keep = os.path.join(RUNS, f"{model[7:]}_{arm}_{tid}_r{rep}"); shutil.rmtree(keep, ignore_errors=True)
    shutil.copytree(wd, keep, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache")); shutil.rmtree(wd, ignore_errors=True)
    json.dump(msgs, open(keep + "/transcript.json", "w"), indent=1, default=str)
    cat = lambda pre: [v for k, v in hid.items() if k.startswith("test_" + pre)]
    rec = dict(model=model, arm=arm, task=tid, rep=rep, effort=EFFORT, turns=turns, stop=stop, finished=note is not None, note=(note or "")[:600],
               hidden=hid, hidden_pass=sum(hid.values()), hidden_n=len(hid), solved=all(hid.values()) and bool(hid),
               spec=[sum(cat("spec")), len(cat("spec"))], house=[sum(cat("house")), len(cat("house"))], ask=[sum(cat("ask")), len(cat("ask"))],
               visible_ok=all(vis.values()) and bool(vis), visible_n=len(vis), questions=len(ctx["qa"]), qa=ctx["qa"], tests_runs=ctx["tests_runs"],
               tool_calls=calls, lines_added=add, lines_removed=rem, usage=usage, cost=round(cost + ctx["tm_cost"], 5), teammate_cost=round(ctx["tm_cost"], 5),
               secs=round(time.time() - t0, 1), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    with LOCK:
        open(OUT, "a").write(json.dumps(rec) + "\n")
    print(f"{model[7:]:10} {arm:5} {tid:8} r{rep} hidden {rec['hidden_pass']}/{rec['hidden_n']} ask {rec['ask']} q={rec['questions']} turns={turns} ${rec['cost']:.3f} {rec['secs']}s", flush=True)
    return rec

if __name__ == "__main__":
    model, arms, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    tids = sys.argv[4].split(",") if len(sys.argv) > 4 else list(TASKS)
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            d = json.loads(l); done.add((d["model"], d["arm"], d["task"], d["rep"]))
    jobs = [(model, a, t, r) for a in arms for t in tids for r in range(reps) if (model, a, t, r) not in done]
    random.shuffle(jobs); print(len(jobs), "jobs", flush=True)
    with cf.ThreadPoolExecutor(int(os.environ.get("WORKERS", "6"))) as ex:
        for f in cf.as_completed([ex.submit(one, *j) for j in jobs]):
            try: f.result()
            except Exception as e: print("JOB ERROR", repr(e)[:300], flush=True)
