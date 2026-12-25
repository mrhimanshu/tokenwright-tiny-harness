"""usage: python run_vague.py <model> <arm> <task> <rep>  -> appends results_vague.jsonl
arms: direct (no questions) | ask (may ask up to 5 questions, then code) | speckit (specify -> clarify (<=5 questions) -> plan -> tasks -> implement)
The product owner is simulated by Sonnet 5.6 with a hidden answer sheet; it answers only what is asked (owner cost logged separately)."""
import json, os, re, subprocess, sys, time, fcntl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run as R
from vague import VAGUE
OWNER = "claude-sonnet-5-6"

def feature(task):
    V = VAGUE[task]
    return V["request"] + "\n\nInterface (exact names and signatures):\n```python\n" + V["interface"] + "\n```"

def owner(task, questions):
    sheet = VAGUE[task]["sheet"]
    msg = ("You are the product owner who asked for this feature:\n\n" + VAGUE[task]["request"] + "\n\nYour private decisions (the only facts you know):\n" + sheet +
           "\n\nA developer sent you the message below. Answer ONLY the questions it actually asks, briefly, using only your decisions. "
           "Do not volunteer decisions nobody asked about. If a question isn't covered by your decisions, say \"your call\". "
           "If the developer offers options or a recommendation, pick what matches your decisions (or correct it).\n\n--- developer message ---\n" + questions)
    r = R.ask(OWNER, [dict(role="user", content=msg)])
    text = "".join(getattr(b, "text", "") for b in r.content)
    u = r.usage; c = (u.input_tokens * 2 + u.output_tokens * 10) / 1e6
    return text, c

def main():
    model, arm, task, rep = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    tag = f"{R.SHORT[model]}_{arm}_{task}_r{rep}"
    out = os.path.join(HERE, "results_vague.jsonl")
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    f = feature(task); pin, pout = R.PRICE[model]
    msgs, turns, cost, ocost, t0 = [], [], 0.0, 0.0, time.time()
    def turn(p):
        nonlocal cost
        msgs.append(dict(role="user", content=p)); ts = time.time()
        r = R.ask(model, msgs); text = "".join(getattr(b, "text", "") for b in r.content)
        msgs.append(dict(role="assistant", content=text or "(no text)")); u = r.usage
        cw = getattr(u, "cache_creation_input_tokens", 0) or 0; cr = getattr(u, "cache_read_input_tokens", 0) or 0
        c = (u.input_tokens * pin + cw * pin * 1.25 + cr * pin * 0.1 + u.output_tokens * pout) / 1e6; cost += c
        turns.append(dict(in_tok=u.input_tokens, cache_w=cw, cache_r=cr, out_tok=u.output_tokens, secs=round(time.time() - ts, 1), cost=round(c, 5), chars=len(text)))
        return text
    answers = None
    if arm == "direct":
        turn(f + "\n\n" + R.TAIL)
    elif arm == "ask":
        q = turn(f + "\n\nBefore you write any code, you can ask me (the product owner) up to 5 questions about anything unclear. "
                 "Put all your questions in this one message and don't write code yet.")
        answers, oc = owner(task, q); ocost += oc
        turn("Answers from the product owner:\n" + answers + "\n\nNow write the code. " + R.TAIL)
    elif arm == "speckit":
        R.TASKS[task] = dict(request=VAGUE[task]["request"], interface=VAGUE[task]["interface"])
        P = R.prompts("speckit", task)
        turn(P[0])
        q = turn("/speckit.clarify\n\nScan the spec for ambiguities and missing decisions that would change the implementation or its tests "
                 "(scope, data rules, edge cases, error handling, limits). Ask me, the product owner, at most 5 clarification questions, highest impact first. "
                 "Each question must be answerable with a short multiple-choice pick (2-5 options, with your recommended option) or a short answer of 5 words or fewer. "
                 "Put all the questions in this one message (numbered); I will answer them together.")
        answers, oc = owner(task, q); ocost += oc
        turn("Answers from the product owner:\n" + answers + "\n\nRecord these answers in the spec (a ## Clarifications section, and update the affected requirements). "
             "Then: " + P[1])
        turn(P[2]); turn(P[3])
    secs = time.time() - t0
    final = msgs[-1]["content"]
    m = re.findall(r"```(?:python|py)\n(.*?)```", final, re.S); code = m[-1] if m else ""
    os.makedirs(os.path.join(HERE, "files_vague"), exist_ok=True)
    json.dump(dict(msgs=msgs, turns=turns, answers=answers), open(os.path.join(HERE, "files_vague", tag + ".conv.json"), "w"))
    fp = os.path.join(HERE, "files_vague", tag + ".py"); open(fp, "w").write(code)
    if not code: chk = dict(passed=0, fails=[], error="nocode")
    else:
        try:
            p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "check.py"), task, fp], capture_output=True, text=True, timeout=300, cwd="/tmp")
            chk = json.loads(p.stdout or '{"passed":0,"fails":[],"error":"nooutput"}')
        except subprocess.TimeoutExpired:
            chk = dict(passed=0, fails=[], error="check timeout")
    from check import SUITES, _Dummy
    chk["total"] = len(SUITES[task](_Dummy()))
    rec = dict(tag=tag, model=model, arm=arm, task=task, rep=rep, calls=len(turns), out_tok=sum(t["out_tok"] for t in turns),
               cost=round(cost, 5), owner_cost=round(ocost, 5), secs=round(secs, 1), code_lines=len(code.splitlines()),
               solved=chk.get("passed") == chk["total"], turns=turns, **chk)
    with open(out, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX); fh.write(json.dumps(rec) + "\n")
    print(f"{tag}: {chk.get('passed')}/{chk['total']} out={rec['out_tok']} ${cost:.4f} {secs:.0f}s {chk.get('fails')} {chk.get('error') or ''}", flush=True)

if __name__ == "__main__": main()
