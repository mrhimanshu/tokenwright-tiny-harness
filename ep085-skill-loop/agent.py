"""Run one coding-agent attempt on one task instance.
usage: python agent.py <model> <split> <task> <arm> <rep>
arm = none | <skill name> (skills/<name>/SKILL.md, listed Claude-Code style: name + description, loaded via load_skill)
Appends a record to $OUT (default results.jsonl); transcript in runs/<tag>.json"""
import json, os, re, shutil, subprocess, sys, time, copy, fcntl
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic

PRICE = {"claude-sonnet-5-5": (2, 10), "claude-sonnet-5-6": (2, 10), "claude-opus-5-5": (4, 20), "claude-opus-5-6": (4, 20), "claude-haiku-5-5": (0.1, 0.5)}
SHORT = {"claude-sonnet-5-5": "s55", "claude-sonnet-5-6": "s56", "claude-opus-5-5": "o55", "claude-opus-5-6": "o56", "claude-haiku-5-5": "h55"}
MAX_TURNS = 20
SITE = "/data/renders/EP085/site"
VENV = "/data/projects/Tokenwright/.venv/bin"
C = anthropic.Anthropic()

TOOLS = [
    {"name": "bash", "description": "Run a bash command in the task's working directory and return stdout+stderr (60 s timeout). `python` has numpy and pandas; platewise is importable.",
     "input_schema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}},
    {"name": "submit", "description": "Submit the final answer (just the value, in the format the task asks for). Ends the task.",
     "input_schema": {"type": "object", "properties": {"answer": {"type": "string"}}, "required": ["answer"]}},
]
SKILL_TOOL = {"name": "load_skill", "description": "Load a skill by name: returns its full SKILL.md instructions.",
              "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}


def parse_skill(path):
    txt = open(path).read()
    m = re.match(r"---\s*\n(.*?)\n---\s*\n", txt, re.S)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            if v:
                meta[k.strip()] = v.strip().strip('"')
    return meta.get("name", "skill"), meta.get("description", ""), txt


def system_prompt(workdir, skill):
    s = (f"You are a coding agent working in a Linux terminal, in the directory {workdir}. "
         f"The Python package `platewise` (plate-reader assay analysis) is installed; its source is in {SITE}/platewise. "
         "The lab analyses all its assays with platewise. "
         "Use the bash tool to inspect files and run code. When you have the answer, call submit with just the value in the requested format.")
    if skill:
        name, desc, _ = skill
        s += ("\n\nAvailable skills (call load_skill with the skill name to read its instructions before working on a task it covers):\n"
              f"- {name}: {desc}")
    return s


def run_bash(cmd, cwd):
    env = dict(os.environ, PATH=VENV + ":" + os.environ["PATH"], PYTHONPATH=SITE, HOME=cwd)
    env.pop("ANTHROPIC_API_KEY", None)
    try:
        p = subprocess.run(["bash", "-c", cmd], cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
        out = (p.stdout + p.stderr)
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


def grade(ans, ref):
    a, (kind, tol) = ans.strip(), ref["tol"]
    exp = ref["answer"]
    try:
        if kind == "set":
            got = sorted(x.strip().upper() for x in re.split(r"[,\s]+", a) if x.strip() and x.strip().lower() != "none")
            return got == sorted(x.upper() for x in exp)
        v = float(re.findall(r"-?\d+(?:\.\d+)?(?:[eE]-?\d+)?", a.replace(",", ""))[0])
        if kind == "exact":
            return v == exp
        if kind == "abs":
            return abs(v - exp) <= tol + 1e-9
        return abs(v - exp) <= tol * abs(exp) + 1e-12
    except (IndexError, ValueError):
        return False


def main():
    model, split, task, arm, rep = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
    tag = f"{SHORT[model]}_{split}_{task}_{arm}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out) if l.strip()):
        return
    src = os.path.join(HERE, "tasks", split, task)
    work = f"/data/renders/EP085/work/{tag}"
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    shutil.copytree(os.path.join(src, "data"), os.path.join(work, "data"))
    skill = None if arm == "none" else parse_skill(os.path.join(HERE, "skills", arm, "SKILL.md"))
    tools = TOOLS + ([SKILL_TOOL] if skill else [])
    question = open(os.path.join(src, "question.txt")).read()
    msgs = [{"role": "user", "content": question}]
    sysp = [{"type": "text", "text": system_prompt(work, skill), "cache_control": {"type": "ephemeral"}}]
    usage = dict(inp=0, out=0, cw=0, cr=0)
    answer, loaded, turns, cmds, t0, snoop, refused = None, False, 0, 0, time.time(), False, False
    while turns < MAX_TURNS and answer is None:
        turns += 1
        r = call(model=model, max_tokens=8000, system=sysp, tools=tools, messages=with_cache(msgs))
        u = r.usage
        usage["inp"] += u.input_tokens; usage["out"] += u.output_tokens
        usage["cw"] += getattr(u, "cache_creation_input_tokens", 0) or 0; usage["cr"] += getattr(u, "cache_read_input_tokens", 0) or 0
        if r.stop_reason == "refusal":
            refused = True
            break
        msgs.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        results = []
        for b in r.content:
            if b.type != "tool_use":
                continue
            if b.name == "bash":
                cmds += 1
                c_ = b.input.get("command", ""); snoop = snoop or ("answer.json" in c_ or "EP085-skill-loop" in c_)
                res = run_bash(c_, work)
            elif b.name == "load_skill":
                if skill and b.input.get("name", "").strip() == skill[0]:
                    loaded = True; res = skill[2]
                else:
                    res = f"No skill named {b.input.get('name')!r}."
            elif b.name == "submit":
                answer = str(b.input.get("answer", "")); res = "Submitted."
            else:
                res = "unknown tool"
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": res})
        if not results:
            if r.stop_reason == "end_turn":
                msgs.append({"role": "user", "content": "Please continue; call submit with the final answer when you have it."})
                continue
            break
        msgs.append({"role": "user", "content": results})
    pin, pout = PRICE[model]
    cost = (usage["inp"] * pin + usage["cw"] * pin * 1.25 + usage["cr"] * pin * 0.1 + usage["out"] * pout) / 1e6
    ref = json.load(open(os.path.join(src, "answer.json")))
    ok = answer is not None and grade(answer, ref)
    rec = dict(tag=tag, model=model, split=split, task=task, arm=arm, rep=rep, ok=ok, answer=answer, expected=ref["answer"],
               loaded=loaded, snoop=snoop, refused=refused, turns=turns, cmds=cmds, usage=usage, cost=round(cost, 5), secs=round(time.time() - t0, 1))
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    json.dump(dict(rec=rec, system=sysp[0]["text"], messages=msgs), open(os.path.join(HERE, "runs", tag + ".json"), "w"), indent=1)
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec), flush=True)
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
