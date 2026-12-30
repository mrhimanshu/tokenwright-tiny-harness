"""usage: python change.py <model> <app> <rep>
Continues the same conversation as run.py (after r0, or r1 if there was a fix round) with two change requests:
r2 = this app's feature (CHANGES[app]), r3 = "add a dark mode toggle, remember my choice". After each, the robot re-runs
EVERY check (original + changes so far). Appends changes.jsonl."""
import json, os, sys, fcntl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import subprocess
import run as R

ASKS = json.loads(subprocess.run(["node", "-e", "import('./apps.mjs').then(m=>console.log(JSON.stringify({A:Object.fromEntries(Object.entries(m.CHANGES).map(([k,c])=>[k,c.ask])),B:m.CHANGE_B.ask})))"],
                                 cwd=HERE, capture_output=True, text=True, check=True).stdout)

def check(app, d, extra):
    lk = open(os.path.join(HERE, ".exec.lock"), "w"); fcntl.flock(lk, fcntl.LOCK_EX)
    try:
        subprocess.run(["node", os.path.join(HERE, "check.mjs"), app, d, extra], capture_output=True, text=True, timeout=900, cwd=HERE)
        return json.load(open(os.path.join(d, "checks.json")))
    except Exception as e:
        return {"passed": 0, "total": None, "checks": [], "error": repr(e)[:300]}
    finally: lk.close()

def main():
    model, app, rep = sys.argv[1], sys.argv[2], int(sys.argv[3])
    tag = f"{R.SHORT[model]}_{app}_r{rep}"
    out = os.path.join(HERE, "changes.jsonl")
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    base = os.path.join(HERE, "runs", tag)
    last = "r1" if os.path.exists(os.path.join(base, "r1", "reply.json")) else "r0"
    rj = json.load(open(os.path.join(base, last, "reply.json")))
    before = json.load(open(os.path.join(base, last, "checks.json"))) if os.path.exists(os.path.join(base, last, "checks.json")) else {"checks": []}
    msgs = rj["messages"] + [{"role": "assistant", "content": rj["reply"]}]
    rec = dict(tag=tag, model=model, app=app, rep=rep, start_from=last, start_passed=[c["id"] for c in before["checks"] if c["ok"]])
    cost = 0
    for rnd, (key, extra) in enumerate([("A", "A"), ("B", "AB")], start=2):
        ask = ASKS["A"][app] if key == "A" else ASKS["B"]
        msgs = msgs + [{"role": "user", "content": ask + "\n\nSend the whole updated file in one ```html code block."}]
        d = os.path.join(base, f"r{rnd}"); os.makedirs(d, exist_ok=True)
        r = R.call(model, msgs); text = "".join(getattr(b, "text", "") for b in r.content)
        u = dict(inp=r.usage.input_tokens, out=r.usage.output_tokens, stop=r.stop_reason); pin, pout = R.PRICE[model]
        c = (u["inp"] * pin + u["out"] * pout) / 1e6; cost += c
        json.dump(dict(messages=msgs, reply=text, usage=u), open(os.path.join(d, "reply.json"), "w"), indent=1)
        code = R.extract(text)
        if code is None: res = {"passed": 0, "total": None, "checks": [], "error": "no html block"}
        else: open(os.path.join(d, "app.html"), "w").write(code); res = check(app, d, extra)
        chk = {x["id"]: x["ok"] for x in res.get("checks", [])}
        rec[f"r{rnd}"] = dict(passed=res["passed"], total=res.get("total"), error=res.get("error"), failed=[k for k, v in chk.items() if not v],
                              broke=[k for k in rec["start_passed"] if chk.get(k) is False], usage=u, cost=round(c, 5), lines=len(code.splitlines()) if code else 0)
        msgs = msgs + [{"role": "assistant", "content": text}]
    rec["cost"] = round(cost, 5)
    with open(out, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX); fh.write(json.dumps(rec) + "\n")
    print(f"{tag}: from {last} | A {rec['r2']['passed']}/{rec['r2']['total']} fail={rec['r2']['failed']} | B {rec['r3']['passed']}/{rec['r3']['total']} fail={rec['r3']['failed']} broke={rec['r3']['broke']} ${cost:.3f}", flush=True)

if __name__ == "__main__": main()
