"""usage: python fix.py <tag>  -- one follow-up turn for a failed port: show the model what a developer would see
(console errors/warnings + first lines of the output), no reference output. Appends fix.jsonl."""
import json, os, sys, time, fcntl, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run as R
from score import score

def main():
    tag = sys.argv[1]
    rec = next(json.loads(l) for l in open(os.path.join(HERE, "results.jsonl")) if json.loads(l)["tag"] == tag)
    d = os.path.join(HERE, "runs", tag); rj = json.load(open(os.path.join(d, "reply.json")))
    se = open(os.path.join(d, "stderr.txt")).read() if os.path.exists(os.path.join(d, "stderr.txt")) else ""
    so = open(os.path.join(d, "stdout.txt")).read() if os.path.exists(os.path.join(d, "stdout.txt")) else ""
    where = "in Chrome" if rec["target"] == "webgpu" else "with Node.js"
    lines = so.strip().splitlines()[:5]
    if rec.get("err") == "no code block":
        msg = "Your reply was cut off before the code block. Please send the full port again, in one ```js code block."
    else:
      msg = (f"I ran your port {where}.\n\nConsole output:\n<console>\n{se[:4000] or '(nothing)'}\n</console>\n\n"
           f"First lines of the output:\n<output>\n" + ("\n".join(l[:200] for l in lines) if lines else "(no output)") + "\n</output>\n\n"
           "Please fix it. Reply with the full corrected code in one ```js code block.")
    kw = dict(model=rec["model"], max_tokens=16000, messages=[{"role": "user", "content": rj["prompt"]},
              {"role": "assistant", "content": rj["reply"].rstrip() or "(empty)"}, {"role": "user", "content": msg}])
    t0 = time.time()
    for i in range(6):
        try:
            with R.C.messages.stream(**kw) as s: r = s.get_final_message(); break
        except Exception as e:
            print("retry", repr(e)[:200]); time.sleep(15 * (i + 1))
    text = "".join(getattr(b, "text", "") for b in r.content)
    fd = d + "_fix1"; os.makedirs(fd, exist_ok=True)
    usage = dict(inp=r.usage.input_tokens, out=r.usage.output_tokens, stop=r.stop_reason)
    json.dump(dict(followup=msg, reply=text, usage=usage), open(os.path.join(fd, "reply.json"), "w"), indent=1)
    pin, pout = R.PRICE[rec["model"]]
    out = dict(tag=tag + "_fix1", base=tag, target=rec["target"], model=rec["model"], task=rec["task"], usage=usage,
               cost=round((usage["inp"] * pin + usage["out"] * pout) / 1e6, 5))
    code = R.extract(text)
    if not code:
        out.update(ran=False, ok=False, err="no code")
    else:
        open(os.path.join(fd, "port.mjs"), "w").write(code)
        lk = open(os.path.join(HERE, ".exec.lock"), "w"); fcntl.flock(lk, fcntl.LOCK_EX)
        if rec["target"] == "webgpu":
            pr = subprocess.run(["node", os.path.join(HERE, "runner.mjs"), fd], capture_output=True, text=True, timeout=400)
            so2 = open(os.path.join(fd, "stdout.txt")).read(); ran = '"ok":true' in pr.stdout
        else:
            pr = subprocess.run(["node", "port.mjs"], cwd=fd, capture_output=True, text=True, timeout=300)
            so2 = pr.stdout; ran = pr.returncode == 0; open(os.path.join(fd, "stdout.txt"), "w").write(so2)
        lk.close()
        out.update(ran=ran, **score(rec["task"], so2))
    with open(os.path.join(HERE, "fix.jsonl"), "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(out) + "\n")
    print(out["tag"], "ok", out["ok"], "wrong", out.get("wrong"), f"${out['cost']:.3f}", flush=True)

if __name__ == "__main__": main()
