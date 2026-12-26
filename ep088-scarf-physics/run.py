"""usage: python run.py <model> <arm> <task> <rep>  -> appends results.jsonl, files/<tag>.*
arms: plain (the request as written) | verify (same + one sentence: test it against known physics before replying)"""
import json, os, re, subprocess, sys, time, fcntl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from tasks import TASKS
PRICE = {"claude-sonnet-5-6": (2, 10), "claude-haiku-5-5": (0.1, 0.5), "claude-opus-5-6": (4, 20)}  # $/M in/out, list (EP081 lab, 22 Dec 2026)
SHORT = {"claude-sonnet-5-6": "s56", "claude-haiku-5-5": "h55", "claude-opus-5-6": "o56"}
C = anthropic.Anthropic()
TAIL = ("Reply with one complete, self-contained Python 3.11 module (numpy and the standard library only) in a single ```python code block. "
        "I'll import it and call simulate() directly.")
VERIFY = ("Before you reply, work out what the correct physics should produce for this setup and make sure your code would actually produce it "
          "(conservation laws, known formulas, stability over the whole run).")

def prompt(arm, task):
    T = TASKS[task]
    f = T["request"] + "\n\nInterface (exact names and signatures):\n```python\n" + T["interface"] + "\n```"
    return f + "\n\n" + (VERIFY + " " if arm == "verify" else "") + TAIL

def ask(model, content):
    kw = dict(model=model, max_tokens=32000, messages=[dict(role="user", content=content)])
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
    pin, pout = PRICE[model]; t0 = time.time()
    p = prompt(arm, task); r = ask(model, p)
    text = "".join(getattr(b, "text", "") for b in r.content); u = r.usage
    cost = (u.input_tokens * pin + u.output_tokens * pout) / 1e6; secs = time.time() - t0
    m = re.findall(r"```(?:python|py)\n(.*?)```", text, re.S); code = m[-1] if m else ""
    os.makedirs(os.path.join(HERE, "files"), exist_ok=True)
    json.dump(dict(prompt=p, reply=text, stop=r.stop_reason), open(os.path.join(HERE, "files", tag + ".conv.json"), "w"))
    fp = os.path.join(HERE, "files", tag + ".py"); open(fp, "w").write(code)
    if not code: chk = dict(passed=0, fails=["nocode"], error="nocode", metrics={})
    else:
        try:
            pr = subprocess.run(["nice", "-n", "10", os.path.join(os.path.dirname(HERE), "..", ".venv", "bin", "python"), "-I", os.path.join(HERE, "check.py"), task, fp],
                                capture_output=True, text=True, errors="replace", timeout=900, cwd="/tmp", env={"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PATH": os.environ["PATH"]})
            chk = json.loads(pr.stdout.strip().splitlines()[-1]) if pr.stdout.strip() else dict(passed=0, fails=["nooutput"], error=pr.stderr[-300:], metrics={})
        except subprocess.TimeoutExpired:
            chk = dict(passed=0, fails=["timeout"], error="check timeout", metrics={})
    total = {"pendulum": 4, "orbit": 4, "bounce": 5, "scarf": 6}[task]
    rec = dict(tag=tag, model=model, arm=arm, task=task, rep=rep, out_tok=u.output_tokens, in_tok=u.input_tokens, stop=r.stop_reason,
               cost=round(cost, 5), secs=round(secs, 1), code_lines=len(code.splitlines()), total=total, solved=chk.get("passed") == total, **chk)
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: {chk.get('passed')}/{total} out={u.output_tokens} ${cost:.4f} {secs:.0f}s {chk.get('fails')} {chk.get('errors') or chk.get('error') or ''}", flush=True)

if __name__ == "__main__": main()
