"""usage: python run.py <model> <arm> <task> <rep>  -> appends results.jsonl, files/<tag>.*
arms: direct | checklist | speckit (specify -> plan -> tasks -> implement, one conversation, Spec Kit 1.5.1 templates)"""
import json, os, re, subprocess, sys, time, fcntl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from tasks import TASKS
PRICE = {"claude-sonnet-5-6": (2, 10), "claude-haiku-5-5": (0.1, 0.5), "claude-opus-5-6": (4, 20)}  # $/M in/out, list (EP081 lab, 22 Dec 2026)
SHORT = {"claude-sonnet-5-6": "s56", "claude-haiku-5-5": "h55", "claude-opus-5-6": "o56"}
C = anthropic.Anthropic()
TPL = {k: open(os.path.join(HERE, "speckit_templates", f"{k}-template.md")).read() for k in ("spec", "plan", "tasks")}
TAIL = ("Reply with one complete, self-contained Python 3.11 module (standard library only) in a single ```python code block. "
        "Hidden tests will import it and call it directly.")

def feature(task):
    T = TASKS[task]
    return T["request"] + "\n\nInterface (exact names and signatures):\n```python\n" + T["interface"] + "\n```"

def prompts(arm, task):
    f = feature(task)
    if arm == "direct":
        return [f + "\n\n" + TAIL]
    if arm == "checklist":
        return [f + "\n\nBefore writing any code, list every requirement in the request above as a numbered checklist. "
                "Then write the module. Then go through the checklist item by item and confirm the code handles it; fix anything it misses. "
                "End with the final module. " + TAIL]
    if arm == "speckit":
        return [
            "/speckit.specify\n\nFeature description:\n" + f + "\n\nCreate the feature specification (spec.md) for this feature using the template below. "
            "Fill every mandatory section with concrete content: prioritized user stories with Given/When/Then acceptance scenarios, edge cases, "
            "numbered functional requirements (FR-001...) that are testable and unambiguous, key entities, measurable success criteria and assumptions. "
            "Capture every requirement in the description. Focus on what users need and why; make informed guesses for anything unspecified and record them "
            "under Assumptions (at most 3 [NEEDS CLARIFICATION] markers, only for decisions that truly change scope). Output the complete spec.md.\n\n"
            "Template:\n```markdown\n" + TPL["spec"] + "\n```",
            "/speckit.plan\n\nThe stack is a single Python 3.11 module, standard library only, tested with hidden unit tests that import it. "
            "Create the implementation plan (plan.md) from the spec using the template below: technical context, constitution check (no constitution: note N/A), "
            "project structure, and the design decisions (research and data model) inline. Output the complete plan.md.\n\nTemplate:\n```markdown\n" + TPL["plan"] + "\n```",
            "/speckit.tasks\n\nGenerate tasks.md from the spec and plan using the template below: setup, foundational, one phase per user story in priority order, "
            "polish; strict checklist format (- [ ] T001 [P] [US1] description with file path). Make sure every functional requirement is covered by at least one task. "
            "Output the complete tasks.md.\n\nTemplate:\n```markdown\n" + TPL["tasks"] + "\n```",
            "/speckit.implement\n\nExecute tasks.md: implement every task phase by phase, following the spec and plan, and check each task off. "
            "Finish with the complete final module. " + TAIL,
        ]
    raise SystemExit("bad arm")

def ask(model, msgs):
    m2 = [dict(x) for x in msgs]
    last = m2[-1]; m2[-1] = dict(role="user", content=[dict(type="text", text=last["content"], cache_control={"type": "ephemeral"})])
    kw = dict(model=model, max_tokens=64000, messages=m2)
    for i in range(6):
        try:
            with C.messages.stream(**kw) as s: return s.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:300], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def main():
    model, arm, task, rep = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    tag = f"{SHORT[model]}_{arm}_{task}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    msgs, turns = [], []
    pin, pout = PRICE[model]; cost = 0.0; t0 = time.time()
    for p in prompts(arm, task):
        msgs.append(dict(role="user", content=p)); ts = time.time()
        r = ask(model, msgs)
        text = "".join(getattr(b, "text", "") for b in r.content)
        msgs.append(dict(role="assistant", content=text or "(no text)"))
        u = r.usage
        cw = getattr(u, "cache_creation_input_tokens", 0) or 0; cr = getattr(u, "cache_read_input_tokens", 0) or 0
        c = (u.input_tokens * pin + cw * pin * 1.25 + cr * pin * 0.1 + u.output_tokens * pout) / 1e6; cost += c
        turns.append(dict(in_tok=u.input_tokens, cache_w=cw, cache_r=cr, out_tok=u.output_tokens, stop=r.stop_reason, secs=round(time.time() - ts, 1), cost=round(c, 5), chars=len(text)))
    secs = time.time() - t0
    final = msgs[-1]["content"]
    m = re.findall(r"```(?:python|py)\n(.*?)```", final, re.S)
    code = m[-1] if m else ""
    os.makedirs(os.path.join(HERE, "files"), exist_ok=True)
    json.dump(dict(msgs=msgs, turns=turns), open(os.path.join(HERE, "files", tag + ".conv.json"), "w"))
    fp = os.path.join(HERE, "files", tag + ".py"); open(fp, "w").write(code)
    if not code: chk = dict(passed=0, fails=[], error="nocode")
    else:
        try:
            p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "check.py"), task, fp], capture_output=True, text=True, timeout=300, cwd="/tmp")
            chk = json.loads(p.stdout or '{"passed":0,"fails":[],"error":"nooutput"}')
        except subprocess.TimeoutExpired:
            chk = dict(passed=0, fails=[], error="check timeout")
    from check import SUITES, _Dummy
    chk["total"] = len(SUITES[task](_Dummy()))
    rec = dict(tag=tag, model=model, arm=arm, task=task, rep=rep, calls=len(turns),
               out_tok=sum(t["out_tok"] for t in turns), in_tok=sum(t["in_tok"] + t["cache_w"] + t["cache_r"] for t in turns),
               cost=round(cost, 5), secs=round(secs, 1), code_lines=len(code.splitlines()), artifact_chars=sum(t["chars"] for t in turns[:-1]),
               solved=chk.get("passed") == chk["total"], turns=turns, **chk)
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: {chk.get('passed')}/{chk['total']} out={rec['out_tok']} ${cost:.4f} {secs:.0f}s {chk.get('fails')} {chk.get('error') or ''}", flush=True)

if __name__ == "__main__": main()
