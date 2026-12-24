"""Skill drafting + acumen-style optimisation loop.
usage:
  python skillopt.py draft <meta_model> <skill_name>             one prompt: package source -> SKILL.md
  python skillopt.py loop <meta_model> <prefix> [max_epochs]      epochs: eval (Haiku, train+val, n=3) -> meta-agent revises -> ...
The loop writes skills/<prefix>_e<k>/SKILL.md and loop_<prefix>.json (val score per epoch, best epoch)."""
import json, os, shutil, subprocess, sys, time, glob, copy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import agent as A
BLIND = os.environ.get("BLIND") == "1"

TASKS = "zprime ic50 hits kinetic qc quadrant percent sb".split()
AGENT_MODEL = "claude-haiku-5-5"
REPS = 3
SKILL_RULES = ("The file must start with YAML frontmatter:\n---\nname: platewise-lab\ndescription: <one or two sentences that tell an agent WHEN to load this skill>\n---\n"
               "followed by Markdown instructions. Coding agents only see the name and description until they choose to load the skill.")


def pkg_source():
    out = []
    for f in sorted(glob.glob(os.path.join(A.SITE, "platewise", "**", "*"), recursive=True)):
        if os.path.isfile(f) and (f.endswith(".py") or f.endswith(".md")):
            out.append(f"<file path=\"{os.path.relpath(f, A.SITE)}\">\n{open(f).read()}</file>")
    return "\n".join(out)


def usage_cost(model, u):
    pin, pout = A.PRICE[model]
    return (u.input_tokens * pin + (getattr(u, "cache_creation_input_tokens", 0) or 0) * pin * 1.25 +
            (getattr(u, "cache_read_input_tokens", 0) or 0) * pin * 0.1 + u.output_tokens * pout) / 1e6


def log_meta(rec):
    with open(os.path.join(HERE, "meta_calls.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")


def draft(meta_model, name):
    p = (f"<package_source>\n{pkg_source()}\n</package_source>\n\n"
         "Our lab analyses plate-reader assays with the Python package platewise (source above). Coding agents (Claude Code style) will be asked "
         "lab analysis questions about .pwx plate files: Z' factors, IC50s, hit counts, kinetic rates, QC pass/fail, 384-well plates, percent inhibition, signal-to-background. "
         "Write a SKILL.md that will help them get these analyses right with platewise.\n" + SKILL_RULES + "\nReply with only the SKILL.md content.")
    r = A.call(model=meta_model, max_tokens=16000, messages=[{"role": "user", "content": p}])
    txt = "".join(getattr(b, "text", "") for b in r.content).strip()
    if txt.startswith("```"):
        txt = txt.split("\n", 1)[1].rsplit("```", 1)[0]
    d = os.path.join(HERE, "skills", name); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "SKILL.md"), "w").write(txt)
    log_meta(dict(kind="draft", skill=name, model=meta_model, cost=round(usage_cost(meta_model, r.usage), 4)))
    print("draft", name, len(txt), "chars")


def run_eval(arm, splits, out):
    jobs = [f"{AGENT_MODEL} {s} {t} {arm} {r}" for s in splits for t in TASKS for r in range(REPS)]
    jf = os.path.join(HERE, f"jobs_{arm}.txt"); open(jf, "w").write("\n".join(jobs) + "\n")
    env = dict(os.environ, OUT=out)
    subprocess.run(["bash", os.path.join(HERE, "sweep.sh"), jf, "8"], env=env, stdout=open(os.path.join(HERE, f"logs/{arm}.log"), "w"), stderr=subprocess.STDOUT)
    recs = [json.loads(l) for l in open(os.path.join(HERE, out)) if l.strip()]
    return [r for r in recs if r["arm"] == arm and r["split"] in splits]


def condense(tag):
    d = json.load(open(os.path.join(HERE, "runs", tag + ".json")))
    exp = "" if BLIND else f" expected={d['rec']['expected']!r}"
    lines = [f"# run {tag}: ok={d['rec']['ok']} loaded_skill={d['rec']['loaded']} answer={d['rec']['answer']!r}{exp}"]
    for m in d["messages"]:
        if isinstance(m["content"], str):
            lines.append(f"[user] {m['content'][:600]}")
            continue
        for b in m["content"]:
            if b.get("type") == "text" and b.get("text", "").strip():
                lines.append(f"[{m['role']} text] {b['text'][:800]}")
            elif b.get("type") == "tool_use":
                lines.append(f"[tool call {b['name']}] {json.dumps(b['input'])[:1500]}")
            elif b.get("type") == "tool_result":
                c = b["content"] if isinstance(b["content"], str) else str(b["content"])
                lines.append(f"[tool result] {c[:700] if not c.startswith('---') else '(skill text, see SKILL.md)'}")
    return "\n".join(lines)


import re
ALLOWED = ("/usr", "/bin", "/dev/null", "/tmp/")


def guard(cmd, ws):
    """Meta-agents may only touch their own workspace (+ package source); returns a reason or None."""
    if ".." in cmd:
        return "relative parent paths"
    for path in re.findall(r"(?<![\w.])/[\w./*-]*", cmd):
        if path in ("/",) or not (path.startswith(ws) or path.startswith(A.SITE) or path.startswith(ALLOWED)):
            return f"path {path} is outside the workspace"
    return None


def meta_revise(meta_model, cur_skill_path, train_recs, new_name, epoch):
    ws = f"/data/renders/EP085/meta_{new_name}"
    shutil.rmtree(ws, ignore_errors=True); os.makedirs(ws)
    shutil.copytree(os.path.join(A.SITE, "platewise"), os.path.join(ws, "platewise_source"))
    for t in TASKS:
        shutil.copytree(os.path.join(HERE, "tasks", "train", t), os.path.join(ws, "train_tasks", t))
        if BLIND:
            os.remove(os.path.join(ws, "train_tasks", t, "answer.json"))
    os.makedirs(os.path.join(ws, "runs")); os.makedirs(os.path.join(ws, "tmp"))
    summ = []
    for r in sorted(train_recs, key=lambda r: r["tag"]):
        open(os.path.join(ws, "runs", r["tag"] + ".txt"), "w").write(condense(r["tag"]))
        summ.append(f"{r['tag']}: ok={r['ok']} loaded_skill={r['loaded']} answer={r['answer']!r}" + ("" if BLIND else f" expected={r['expected']!r}") + f" turns={r['turns']}")
    open(os.path.join(ws, "runs", "SUMMARY.txt"), "w").write("\n".join(summ) + "\n")
    if cur_skill_path:
        shutil.copy(cur_skill_path, os.path.join(ws, "SKILL.md"))
    n_ok = sum(r["ok"] for r in train_recs); n_load = sum(r["loaded"] for r in train_recs)
    prompt = (f"You maintain the skill file that coding agents ({AGENT_MODEL}) use when they analyse this lab's plate-reader assays with the Python package platewise.\n"
              f"Workspace: {ws}\n- platewise_source/: the package source\n"
              + ("- train_tasks/<task>/: question.txt, data/ (the lab's correct answers are NOT shown; you only see whether each run was graded correct)\n" if BLIND else "- train_tasks/<task>/: question.txt, data/, answer.json (the lab's correct answer)\n") +
              ("- runs/: one condensed transcript per agent run on the training tasks, and runs/SUMMARY.txt (ok, loaded_skill, answer)\n" if BLIND else "- runs/: one condensed transcript per agent run on the training tasks, and runs/SUMMARY.txt (ok, loaded_skill, answer vs expected)\n")
              + ("- SKILL.md: the current skill the agents had\n" if cur_skill_path else "- (the agents had NO skill this round)\n") +
              f"\nThis round: {n_ok}/{len(train_recs)} training runs correct" + (f", skill loaded in {n_load}/{len(train_recs)}" if cur_skill_path else "") + ".\n"
              "Find out WHY runs failed: wrong method or options, missed lab conventions, or the skill not being loaded (then improve the description). "
              "Use bash to inspect files and run python (platewise is importable) to test which analysis choices reproduce the lab's answers. "
              "Then write an improved SKILL.md with write_skill. It is tested on NEW plates and questions, so write general, correct instructions and "
              "conventions (never hard-code these answers). Keep it concise and actionable.\n" + SKILL_RULES +
              "\nCall write_skill with the full file, then finish.")
    tools = [A.TOOLS[0],
             {"name": "write_skill", "description": "Write the new SKILL.md (full content).", "input_schema": {"type": "object", "properties": {"content": {"type": "string"}}, "required": ["content"]}},
             {"name": "finish", "description": "Finish after write_skill.", "input_schema": {"type": "object", "properties": {}}}]
    msgs = [{"role": "user", "content": prompt}]
    content, cost, turns = None, 0.0, 0
    while turns < 40:
        turns += 1
        r = A.call(model=meta_model, max_tokens=16000, tools=tools, messages=A.with_cache(msgs))
        cost += usage_cost(meta_model, r.usage)
        msgs.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        res, done = [], False
        for b in r.content:
            if b.type != "tool_use":
                continue
            if b.name == "bash":
                cmd_ = b.input.get("command", "")
                bad = guard(cmd_, ws)
                out = f"Blocked: {bad}. Stay inside your workspace {ws} (and the platewise source)." if bad else A.run_bash(cmd_.replace("/tmp/", ws + "/tmp/"), ws)
                if bad:
                    log_meta(dict(kind="blocked", skill=new_name, cmd=cmd_[:300]))
            elif b.name == "write_skill":
                content = b.input.get("content", ""); out = "Written."
            else:
                done = True; out = "ok"
            res.append({"type": "tool_result", "tool_use_id": b.id, "content": out})
        if not res:
            if content:
                break
            msgs.append({"role": "user", "content": "Please continue: write the SKILL.md with write_skill, then finish."}); continue
        msgs.append({"role": "user", "content": res})
        if done and content:
            break
    if turns >= 40 and not content:
        msgs.append({"role": "user", "content": "Out of turns: call write_skill now."})
    d = os.path.join(HERE, "skills", new_name); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "SKILL.md"), "w").write(content or open(cur_skill_path).read())
    json.dump(msgs, open(os.path.join(d, "meta_transcript.json"), "w"), indent=1)
    log_meta(dict(kind="revise", skill=new_name, model=meta_model, epoch=epoch, turns=turns, cost=round(cost, 4), wrote=bool(content)))
    print("revised ->", new_name, "turns", turns, "cost", round(cost, 3), flush=True)


def loop(meta_model, prefix, max_epochs=4):
    out = "loop.jsonl"
    state_f = os.path.join(HERE, f"loop_{prefix}.json")
    st = json.load(open(state_f)) if os.path.exists(state_f) else dict(epochs=[])
    base = [r for r in run_eval("none", ["train"], out)]
    cur, cur_path, best_val, stale = None, None, -1, 0
    train_recs = base
    for e in range(1, max_epochs + 1):
        name = f"{prefix}_e{e}"
        if not os.path.exists(os.path.join(HERE, "skills", name, "SKILL.md")):
            meta_revise(meta_model, cur_path, train_recs, name, e)
        recs = run_eval(name, ["train", "val"], out)
        tr = [r for r in recs if r["split"] == "train"]; va = [r for r in recs if r["split"] == "val"]
        vs = sum(r["ok"] for r in va) / len(va)
        ep = dict(epoch=e, skill=name, train=sum(r["ok"] for r in tr) / len(tr), val=vs,
                  load_train=sum(r["loaded"] for r in tr) / len(tr), load_val=sum(r["loaded"] for r in va) / len(va),
                  agent_cost=round(sum(r["cost"] for r in recs), 4))
        st["epochs"] = [x for x in st["epochs"] if x["epoch"] != e] + [ep]
        print(json.dumps(ep), flush=True)
        if vs > best_val + 0.05:
            best_val, stale = vs, 0
        else:
            stale += 1
        st["best"] = max(st["epochs"], key=lambda x: (x["val"], -x["epoch"]))["skill"]
        json.dump(st, open(state_f, "w"), indent=1)
        if vs >= 1.0 or stale >= 2:
            break
        cur_path, train_recs = os.path.join(HERE, "skills", name, "SKILL.md"), tr
    print("best", st["best"])


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    if sys.argv[1] == "draft":
        draft(sys.argv[2], sys.argv[3])
    else:
        loop(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 4)
