"""usage: python run.py <model> <task> <rep>  -> appends results.jsonl, files/<tag>.py"""
import json, os, re, subprocess, sys, time, fcntl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from tasks import TASKS
# $/M tokens, list (anthropic.com 21 Dec 2026: 5.6 "same price" as 5.5)
PRICE = {"claude-sonnet-5-5": (2, 10), "claude-sonnet-5-6": (2, 10), "claude-opus-5-5": (4, 20), "claude-opus-5-6": (4, 20), "claude-haiku-5-5": (0.1, 0.5)}
SHORT = {"claude-sonnet-5-5": "s55", "claude-sonnet-5-6": "s56", "claude-opus-5-5": "o55", "claude-opus-5-6": "o56", "claude-haiku-5-5": "h55"}
C = anthropic.Anthropic()
def prompt(task):
    T = TASKS[task]
    return (T["spec"] + "\n\nReply with one complete, self-contained Python 3.11 module (standard library only) in a single "
            "```python code block. Hidden tests will import it and call the function directly.")
def ask(model, user):
    kw = dict(model=model, max_tokens=64000, messages=[{"role": "user", "content": user}])
    if os.environ.get("EFFORT"): kw["output_config"] = {"effort": os.environ["EFFORT"]}
    for i in range(6):
        try:
            with C.messages.stream(**kw) as s: return s.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:300], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")
def main():
    model, task, rep = sys.argv[1], sys.argv[2], int(sys.argv[3])
    eff = os.environ.get("EFFORT", "default")
    tag = f"{SHORT[model]}_{task}_{eff}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    t0 = time.time(); r = ask(model, prompt(task)); secs = time.time() - t0
    text = "".join(getattr(b, "text", "") for b in r.content)
    m = re.findall(r"```(?:python|py)?\n(.*?)```", text, re.S)
    code = max(m, key=len) if m else ""
    os.makedirs(os.path.join(HERE, "files"), exist_ok=True)
    open(os.path.join(HERE, "files", tag + ".reply.json"), "w").write(json.dumps(dict(text=text, usage=r.usage.model_dump(), stop=r.stop_reason, secs=secs)))
    fp = os.path.join(HERE, "files", tag + ".py"); open(fp, "w").write(code)
    from codescan import banned_hits
    banned = banned_hits(code, TASKS[task]["banned"])
    if not code: chk = dict(passed=0, total=0, error="nocode")
    else:
        try:
            p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "check.py"), task, fp], capture_output=True, text=True, timeout=600, cwd="/tmp")
            chk = json.loads(p.stdout or '{"passed":0,"error":"nooutput"}')
        except subprocess.TimeoutExpired:
            chk = dict(passed=0, error="check timeout")
    from tasks import cases
    chk["total"] = len(cases(task)); chk.pop("task", None)
    pin, pout = PRICE[model]; u = r.usage
    tin, tout = u.input_tokens, u.output_tokens
    rec = dict(tag=tag, model=model, task=task, effort=eff, rep=rep, stop=r.stop_reason, in_tok=tin, out_tok=tout,
               cost=round((tin * pin + tout * pout) / 1e6, 5), secs=round(secs, 1), code_lines=len(code.splitlines()),
               banned=banned, solved=(chk.get("passed") == chk["total"] and not banned), **chk, reply_tail=text[-800:])
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: {chk.get('passed')}/{chk['total']} solved={rec['solved']} out={tout} ${rec['cost']:.3f} {secs:.0f}s {chk.get('error') or ''} {banned or ''}", flush=True)
if __name__ == "__main__": main()
