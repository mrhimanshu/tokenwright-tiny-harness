"""usage: python run.py <arm> <task> <rep>   -> appends results.jsonl (OUT env), files/<tag>.py
arms: gemma (local llama-server :8091), qwen (local :8092), h55 (Haiku 5.5), s56 (Sonnet 5.6), o56 (Opus 5.6)
Every arm gets the same prompt; one shot, no feedback (the cascade is computed afterwards from these runs).
"""
import json, os, re, subprocess, sys, time, fcntl, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from tasks import TASKS
API = {"h55": "claude-haiku-5-5", "s56": "claude-sonnet-5-6", "o56": "claude-opus-5-6"}
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}  # $/M, list price 21 Dec 2026
LOCAL = {"gemma": (8091, dict(temperature=1.0, top_p=0.95, top_k=64)),
         "qwen": (8092, dict(temperature=0.7, top_p=0.8, top_k=20, min_p=0, chat_template_kwargs={"enable_thinking": False}))}

def prompt(task):
    return (TASKS[task]["spec"] + "\nReply with one complete, self-contained Python 3.11 module (standard library only) "
            "in a single ```python code block. Tests will import it and call the function directly.")

def ask_api(model, user):
    os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
    import anthropic
    C = anthropic.Anthropic()
    for i in range(6):
        try:
            with C.messages.stream(model=model, max_tokens=32000, messages=[{"role": "user", "content": user}]) as s:
                r = s.get_final_message()
            text = "".join(getattr(b, "text", "") for b in r.content)
            return text, r.usage.input_tokens, r.usage.output_tokens, r.stop_reason
        except Exception as e:
            print("retry", repr(e)[:300], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def ask_local(arm, user):
    port, samp = LOCAL[arm]
    body = dict(messages=[{"role": "user", "content": user}], max_tokens=7500, **samp)
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=1800))
    m = r["choices"][0]
    ask_local.reasoning = m["message"].get("reasoning_content") or ""
    return m["message"].get("content") or "", r["usage"]["prompt_tokens"], r["usage"]["completion_tokens"], m.get("finish_reason")

def extract(text):
    m = re.search(r"```(?:python|py|Python)?[ \t]*\n(.*?)^```[ \t]*$", text, re.S | re.M)
    if m: return m.group(1)
    m = re.findall(r"```(?:python|py)?\n(.*?)```", text, re.S)
    return max(m, key=len) if m else ""

def main():
    arm, task, rep = sys.argv[1], sys.argv[2], int(sys.argv[3])
    tag = f"{arm}_{task}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    t0 = time.time()
    text, tin, tout, stop = (ask_api(API[arm], prompt(task)) if arm in API else ask_local(arm, prompt(task)))
    secs = time.time() - t0
    os.makedirs(os.path.join(HERE, "files"), exist_ok=True)
    open(os.path.join(HERE, "files", tag + ".reply.json"), "w").write(json.dumps(dict(reasoning=getattr(ask_local, "reasoning", ""), text=text, tin=tin, tout=tout, stop=stop, secs=secs)))
    code = extract(text); fp = os.path.join(HERE, "files", tag + ".py"); open(fp, "w").write(code)
    if not code: chk = dict(visible_ok=False, visible_pass=0, passed=0, error="nocode")
    else:
        try:
            p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "check.py"), task, fp], capture_output=True, text=True, timeout=900, cwd="/tmp")
            chk = json.loads(p.stdout or '{"passed":0,"visible_ok":false,"error":"nooutput"}')
        except subprocess.TimeoutExpired:
            chk = dict(passed=0, visible_ok=False, error="check timeout")
    from tasks import hidden_cases
    chk["total"] = len(hidden_cases(task)); chk.pop("task", None)
    cost = 0.0
    if arm in API:
        pin, pout = PRICE[API[arm]]; cost = (tin * pin + tout * pout) / 1e6
    rec = dict(tag=tag, arm=arm, task=task, tier=TASKS[task]["tier"], rep=rep, stop=stop, in_tok=tin, out_tok=tout,
               cost=round(cost, 5), secs=round(secs, 1), solved=chk.get("passed") == chk["total"], **chk)
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: vis={chk.get('visible_ok')} {chk.get('passed')}/{chk['total']} out={tout} ${cost:.4f} {secs:.0f}s {chk.get('error') or ''}", flush=True)

if __name__ == "__main__": main()
