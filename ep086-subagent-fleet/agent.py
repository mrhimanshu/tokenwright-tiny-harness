"""One attempt at one question about the harbor repo.
usage: python agent.py <arm> <qid> <rep>
arms:  solo_h55  = Haiku 5.5 alone (bash + submit)
       solo_o55  = Opus 5.5 alone (bash + submit)
       solo_s55  = Sonnet 5.5 alone
       fleet     = Opus 5.5 lead WITHOUT bash, delegates to Haiku 5.5 subagents (bash + report), parallel calls run concurrently
       fleet_p   = like fleet, but told to split the work across >= 3 parallel subagents in its first turn
       fleet_v   = Opus 5.5 lead WITH bash + delegate (can verify what subagents say)
Appends a record to $OUT (default results.jsonl); transcript in runs/<tag>.json"""
import json, os, re, shutil, subprocess, sys, time, copy, fcntl, threading
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic

PRICE = {"claude-sonnet-5-5": (2, 10), "claude-opus-5-5": (4, 20), "claude-haiku-5-5": (0.1, 0.5)}
H, O, S = "claude-haiku-5-5", "claude-opus-5-5", "claude-sonnet-5-5"
ARMS = {"solo_h55": (H, False, True), "solo_o55": (O, False, True), "solo_s55": (S, False, True),
        "fleet": (O, True, False), "fleet_v": (O, True, True), "fleet_p": (O, True, False)}
LEAD_TURNS, SUB_TURNS = 25, 15
C = anthropic.Anthropic()
LOCK = threading.Lock()

BASH = {"name": "bash", "description": "Run a bash command in the repo directory and return stdout+stderr (60 s timeout). `python` is Python 3.",
        "input_schema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}
SUBMIT = {"name": "submit", "description": "Submit the final answer (just the value, in the format the question asks for). Ends the task.",
          "input_schema": {"type": "object", "properties": {"answer": {"type": "string"}}, "required": ["answer"]}}
DELEGATE = {"name": "delegate", "description": "Start a subagent (Claude Haiku 5.5: fast and cheap) that has a bash shell in the same repo. "
            "It sees ONLY the task text you write here (not the question or your notes), works on its own, and returns a written report. "
            "Call delegate several times in one turn to run subagents in parallel.",
            "input_schema": {"type": "object", "properties": {"task": {"type": "string"}}, "required": ["task"]}}
REPORT = {"name": "report", "description": "Return your final report to the lead agent. Ends your work.",
          "input_schema": {"type": "object", "properties": {"report": {"type": "string"}}, "required": ["report"]}}


def run_bash(cmd, cwd):
    env = dict(PATH="/usr/local/bin:/usr/bin:/bin", HOME=cwd, PYTHONDONTWRITEBYTECODE="1", LANG="C.UTF-8")
    try:
        p = subprocess.run(["bash", "-c", cmd], cwd=cwd, env=env, capture_output=True, text=True, errors="replace", timeout=60)
        out = p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        out = "[timed out after 60 s]"
    return out[-8000:] if out else "[no output]"


def with_cache(msgs):
    m = copy.deepcopy(msgs)
    last = m[-1]
    if isinstance(last["content"], str):
        last["content"] = [{"type": "text", "text": last["content"]}]
    last["content"][-1]["cache_control"] = {"type": "ephemeral"}
    return m


def call(**kw):
    for i in range(8):
        try:
            return C.messages.create(**kw)
        except Exception as e:
            print("retry", repr(e)[:200], flush=True); time.sleep(10 * (i + 1))
    raise RuntimeError("API failed")


class Meter:
    def __init__(self):
        self.u = {}

    def add(self, model, u):
        with LOCK:
            d = self.u.setdefault(model, dict(inp=0, out=0, cw=0, cr=0, calls=0))
            d["inp"] += u.input_tokens; d["out"] += u.output_tokens; d["calls"] += 1
            d["cw"] += getattr(u, "cache_creation_input_tokens", 0) or 0
            d["cr"] += getattr(u, "cache_read_input_tokens", 0) or 0

    def cost(self, model=None):
        tot = 0
        for m, d in self.u.items():
            if model and m != model:
                continue
            pi, po = PRICE[m]
            tot += (d["inp"] * pi + d["cw"] * pi * 1.25 + d["cr"] * pi * 0.1 + d["out"] * po) / 1e6
        return tot


def loop(model, system, first, tools, workdir, meter, max_turns, end_tool, on_delegate=None, log=None):
    """Generic tool loop. Returns (final_text or None, turns, msgs, stats)."""
    msgs = [{"role": "user", "content": first}]
    sysp = [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
    final, turns, stats = None, 0, dict(bash=0, delegates=0, refused=False)
    while turns < max_turns and final is None:
        turns += 1
        r = call(model=model, max_tokens=8000, system=sysp, tools=tools, messages=with_cache(msgs))
        meter.add(model, r.usage)
        if r.stop_reason == "refusal":
            stats["refused"] = True; break
        msgs.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        uses = [b for b in r.content if b.type == "tool_use"]
        if not uses:
            msgs.append({"role": "user", "content": f"Please continue; call {end_tool} when you are done."})
            continue
        dels = [b for b in uses if b.name == "delegate"]
        dres = {}
        if dels:
            stats["delegates"] += len(dels)
            with ThreadPoolExecutor(max_workers=len(dels)) as ex:
                futs = {b.id: ex.submit(on_delegate, b.input.get("task", "")) for b in dels}
                dres = {k: f.result() for k, f in futs.items()}
        results = []
        for b in uses:
            if b.name == "bash":
                stats["bash"] += 1
                res = run_bash(b.input.get("command", ""), workdir)
            elif b.name == "delegate":
                res = dres[b.id]
            elif b.name == end_tool:
                final = str(b.input.get("answer", b.input.get("report", ""))); res = "Done."
            else:
                res = "unknown tool"
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": res})
        msgs.append({"role": "user", "content": results})
    return final, turns, msgs, stats


def norm(s):
    return re.sub(r"[`'\"\s]", "", s or "").strip().rstrip(".").lower()


def grade(ans, q):
    if ans is None:
        return False
    kind, exp = q["kind"], q["answer"]
    if kind == "str":
        return norm(ans) == norm(exp)
    if kind == "set":
        got = sorted(set(norm(x) for x in re.split(r"[,\n]+", ans) if norm(x)))
        return got == sorted(norm(x) for x in exp)
    if kind == "crash":
        return exp[0] in ans.replace("\\", "/") and exp[1] in ans and ans.count(".py") == 1
    try:
        v = float(re.findall(r"-?\d+(?:\.\d+)?", ans.replace(",", ""))[0])
    except IndexError:
        return False
    return abs(v - exp) <= (q["tol"] or 0) + 1e-9


def main():
    arm, qid, rep = sys.argv[1], sys.argv[2], int(sys.argv[3])
    tag = f"{arm}_{qid}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out) if l.strip()):
        return
    q = next(x for x in json.load(open(os.path.join(HERE, "questions.json"))) if x["id"] == qid)
    work = f"/data/renders/EP086/work/{tag}"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(os.path.join(HERE, "repo"), work)
    model, can_delegate, can_bash = ARMS[arm]
    meter, subs = Meter(), []
    t0 = time.time()

    def delegate(task):
        ts = time.time()
        sysp = (f"You are a subagent working in a Linux terminal in the repo directory {work} (a Python monorepo called harbor). "
                "Use the bash tool to inspect files and run code. When done, call report with your findings for the lead agent.")
        rep_, turns, msgs, st = loop(H, sysp, task, [BASH, REPORT], work, meter, SUB_TURNS, "report")
        rec = dict(task=task, report=rep_, turns=turns, bash=st["bash"], secs=round(time.time() - ts, 1))
        with LOCK:
            subs.append(dict(rec, messages=msgs))
        return rep_ if rep_ is not None else f"[subagent stopped after {turns} turns without a report]"

    if can_delegate:
        sysp = (f"You are the lead agent answering a question about a Python monorepo called harbor (directory {work}). "
                + ("You have a bash tool, and you can also " if can_bash else "You cannot run commands yourself: ")
                + "delegate exploration to subagents (Claude Haiku 5.5, cheaper and faster than you) with the delegate tool; "
                "you can start several in parallel. Plan the work, combine their reports, and call submit with just the final value."
                + (" Split the work across at least 3 subagents, all started in parallel in your first turn." if arm == "fleet_p" else ""))
        tools = ([BASH] if can_bash else []) + [DELEGATE, SUBMIT]
    else:
        sysp = (f"You are a coding agent working in a Linux terminal in the repo directory {work} (a Python monorepo called harbor). "
                "Use the bash tool to inspect files and run code. When you have the answer, call submit with just the value in the requested format.")
        tools = [BASH, SUBMIT]
    ans, turns, msgs, st = loop(model, sysp, q["q"], tools, work, meter, LEAD_TURNS, "submit", on_delegate=delegate)
    ok = grade(ans, q)
    rec = dict(tag=tag, arm=arm, qid=qid, rep=rep, ok=ok, answer=ans, expected=q["answer"], turns=turns, bash=st["bash"],
               delegates=st["delegates"], sub_turns=sum(s["turns"] for s in subs), sub_bash=sum(s["bash"] for s in subs),
               refused=st["refused"], usage=meter.u, cost=round(meter.cost(), 5), cost_lead=round(meter.cost(model), 5),
               cost_sub=round(meter.cost(H) if model != H else 0, 5), secs=round(time.time() - t0, 1))
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    json.dump(dict(rec=rec, system=sysp, messages=msgs, subagents=subs), open(os.path.join(HERE, "runs", tag + ".json"), "w"), indent=1)
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(json.dumps({k: rec[k] for k in ("tag", "ok", "answer", "turns", "delegates", "cost", "secs")}), flush=True)
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
