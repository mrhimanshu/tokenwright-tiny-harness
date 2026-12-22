"""usage: python run.py <model> <task> <arm> <rep>   -> appends results.jsonl, files/<tag>.py
arms: full = reply with the complete updated file
      diff = reply with SEARCH/REPLACE blocks only
      tool = str_replace tool calls (the way Claude Code edits files)"""
import json, os, re, subprocess, sys, time, difflib, fcntl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from tasks import TASKS, original, buggy, bug_line
PRICE = {"haiku": (1.0, 5.0), "sonnet": (3.0, 15.0), "opus": (5.0, 25.0)}  # $/M tokens, list
C = anthropic.Anthropic()
SYSTEM = "You are a senior Python engineer working in an existing codebase."
FMT = {
    "full": "Reply with the complete updated file in one ```python block.",
    "diff": ("Reply with only the change, as one or more SEARCH/REPLACE blocks in this exact format:\n"
             "<<<<<<< SEARCH\n(exact existing lines)\n=======\n(new lines)\n>>>>>>> REPLACE\n"
             "The SEARCH text must match the file exactly."),
    "free": "",
    "tool": "Make the fix with the str_replace tool, then reply with one short sentence.",
}
TOOL = [{"name": "str_replace", "description": "Replace an exact, unique snippet of the file with new text.",
         "input_schema": {"type": "object", "properties": {
             "old_str": {"type": "string", "description": "exact existing text, must occur exactly once"},
             "new_str": {"type": "string"}}, "required": ["old_str", "new_str"]}}]

def ask(model, msgs, tools=None):
    kw = dict(model=model, max_tokens=int(os.environ.get("MAXTOK", "48000")), system=SYSTEM, messages=msgs)
    if tools: kw["tools"] = tools
    for i in range(6):
        try:
            with C.messages.stream(**kw) as s: return s.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:200], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def diffstat(a, b, bl):
    """changed lines (removed + added, counted on the original side as hunks) and how many sit outside the bug line +-2"""
    sm = difflib.SequenceMatcher(None, a.splitlines(), b.splitlines(), autojunk=False)
    changed, outside = 0, 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal": continue
        n = max(i2 - i1, j2 - j1); changed += n
        if not (i1 <= bl + 2 and i2 >= bl - 3): outside += n      # bl is 1-based; hunk [i1,i2) 0-based
    return changed, outside

def main():
    model, task, arm, rep = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    short = next(k for k in PRICE if k in model); tag = f"{short}_{task}_{arm}_r{rep}"
    out = os.path.join(HERE, "results.jsonl")
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    src = buggy(task); name = task + ".py"
    user = (f"Here is `{name}` from our codebase:\n```python\n{src}```\n\nBug report: {TASKS[task]['report']}\n\n"
            f"Fix the bug. {FMT[arm]}").rstrip() + "\n"
    msgs = [{"role": "user", "content": user}]; t0 = time.time(); calls = []; status = "ok"; cur = src; text = ""
    if arm == "tool":
        for turn in range(8):
            r = ask(model, msgs, TOOL); calls.append(r)
            msgs.append({"role": "assistant", "content": r.content})
            uses = [b for b in r.content if b.type == "tool_use"]
            text += "".join(getattr(b, "text", "") for b in r.content)
            if not uses: break
            res = []
            for u in uses:
                o, n = u.input.get("old_str", ""), u.input.get("new_str", "")
                k = cur.count(o) if o else 0
                if k == 1: cur = cur.replace(o, n); msg = "OK, replaced."
                else: msg = f"Error: old_str found {k} times; it must match exactly once."
                res.append({"type": "tool_result", "tool_use_id": u.id, "content": msg})
            msgs.append({"role": "user", "content": res})
        else: status = "turn_limit"
        new = cur
    else:
        r = ask(model, msgs); calls.append(r)
        text = "".join(getattr(b, "text", "") for b in r.content)
        if arm == "free":
            m = re.findall(r"```(?:python|py)?\n(.*?)```", text, re.S)
            big = max(m, key=len) if m else ""
            if m and len(big.splitlines()) >= 0.8 * len(src.splitlines()): new = big; status = "free_full"
            else: new = src; status = "free_snippet"
            if r.stop_reason == "max_tokens": status = "truncated"
        elif arm == "full":
            m = re.findall(r"```(?:python|py)?\n(.*?)```", text, re.S)
            new = max(m, key=len) if m else ""
            if not m: status = "nocode"
            if r.stop_reason == "max_tokens": status = "truncated"
        else:
            blocks = re.findall(r"<<<<<<< SEARCH\n(.*?)\n?=======\n(.*?)\n?>>>>>>> REPLACE", text, re.S)
            new = src
            if not blocks: status = "noblocks"
            for s_, rp in blocks:
                if new.count(s_) == 1: new = new.replace(s_, rp)
                else: status = "apply_fail"
    secs = time.time() - t0
    os.makedirs(os.path.join(HERE, "files"), exist_ok=True)
    fp = os.path.join(HERE, "files", tag + ".py"); open(fp, "w").write(new)
    chk = json.loads(subprocess.run([sys.executable, os.path.join(HERE, "check.py"), task, fp],
                                    capture_output=True, text=True, timeout=120).stdout or "{}")
    changed, outside = diffstat(original(task), new, bug_line(task))
    pin, pout = PRICE[short]
    tin = sum(c.usage.input_tokens for c in calls); tout = sum(c.usage.output_tokens for c in calls)
    rec = dict(tag=tag, model=model, task=task, arm=arm, rep=rep, status=status, calls=len(calls),
               in_tok=tin, out_tok=tout, cost=round((tin * pin + tout * pout) / 1e6, 5), secs=round(secs, 1),
               stop=[c.stop_reason for c in calls], lines_changed=changed, lines_outside=outside,
               file_lines=len(src.splitlines()), new_lines=len(new.splitlines()), **chk, reply=text[-1500:])
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: {status} fixed={chk.get('fixed')} regress={chk.get('regress')} out={tout} ${rec['cost']:.3f} "
          f"{secs:.0f}s changed={changed} outside={outside}", flush=True)

if __name__ == "__main__": main()
