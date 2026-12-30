"""usage: python run.py <model> <app> <rep>
Round 0: ask Claude for the app from the one-line description (+ test ids), run the hidden checks.
Round 1 (only if something failed): send ONE user-style bug report (the first failing check, in plain words), re-run all checks.
Appends results.jsonl; files in runs/<tag>/r0, r1."""
import json, os, re, sys, time, fcntl, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}  # $/M in, out (as EP096)
SHORT = {"claude-haiku-5-5": "h55", "claude-sonnet-5-6": "s56", "claude-opus-5-6": "o56"}
C = anthropic.Anthropic()
SPEC = json.loads(subprocess.run(["node", "-e", "import('./apps.mjs').then(m=>console.log(JSON.stringify(Object.fromEntries(Object.entries(m.APPS).map(([k,a])=>[k,{desc:a.desc,ids:a.ids}])))))"],
                                 cwd=HERE, capture_output=True, text=True, check=True).stdout)

def prompt(app):
    s = SPEC[app]
    ids = "\n".join(f'- data-testid="{k}": {v}' for k, v in s["ids"].items())
    return (f"Build me this app:\n\n\"{s['desc']}\"\n\n"
            "Make it a single-file web app (one HTML file, inline CSS and JavaScript, no libraries, no network) that works well in a phone browser.\n"
            f"Our test robot finds elements by data-testid, so put these attributes on the right elements:\n{ids}\n\n"
            "Reply with the whole file in one ```html code block.")

def call(model, msgs):
    for i in range(6):
        try:
            with C.messages.stream(model=model, max_tokens=16000, messages=msgs) as s: return s.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:300], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def extract(text):
    m = re.findall(r"```(?:html|HTML)?\s*\n(.*?)```", text, re.S)
    return max(m, key=len) if m else None

def check(app, d):
    lk = open(os.path.join(HERE, ".exec.lock"), "w"); fcntl.flock(lk, fcntl.LOCK_EX)
    try:
        p = subprocess.run(["node", os.path.join(HERE, "check.mjs"), app, d], capture_output=True, text=True, timeout=900, cwd=HERE)
        return json.load(open(os.path.join(d, "checks.json")))
    except Exception as e:
        return {"app": app, "passed": 0, "total": None, "checks": [], "error": repr(e)[:300]}
    finally: lk.close()

def round_(model, app, msgs, d):
    os.makedirs(d, exist_ok=True)
    t0 = time.time(); r = call(model, msgs); api_s = time.time() - t0
    text = "".join(getattr(b, "text", "") for b in r.content)
    u = dict(inp=r.usage.input_tokens, out=r.usage.output_tokens, stop=r.stop_reason)
    pin, pout = PRICE[model]; cost = (u["inp"] * pin + u["out"] * pout) / 1e6
    json.dump(dict(messages=msgs, reply=text, usage=u), open(os.path.join(d, "reply.json"), "w"), indent=1)
    code = extract(text)
    if code is None:
        res = {"passed": 0, "total": None, "checks": [], "error": "no html block"}
    else:
        open(os.path.join(d, "app.html"), "w").write(code); res = check(app, d)
    return text, res, dict(usage=u, cost=round(cost, 5), api_s=round(api_s, 1), lines=len(code.splitlines()) if code else 0)

def main():
    model, app, rep = sys.argv[1], sys.argv[2], int(sys.argv[3])
    tag = f"{SHORT[model]}_{app}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    base = os.path.join(HERE, "runs", tag)
    msgs = [{"role": "user", "content": prompt(app)}]
    text0, res0, m0 = round_(model, app, msgs, os.path.join(base, "r0"))
    rec = dict(tag=tag, model=model, app=app, rep=rep, r0=dict(passed=res0["passed"], total=res0.get("total"), error=res0.get("error"),
               failed=[c["id"] for c in res0.get("checks", []) if not c["ok"]], **m0))
    fails = [c for c in res0.get("checks", []) if not c["ok"]]
    if res0.get("error") or fails:
        if fails:
            f = fails[0]; saw = f["saw"]
            if saw.startswith("ERROR: no element"): bug = f"I tried it: {f['act']}, but your app is missing {saw[7:]} (our robot needs it)."
            else: bug = f"I tried it: I {f['act']}. I expected {f['want']}, but it showed: {saw}"
        else: bug = "I couldn't find the HTML file in your reply."
        msgs1 = msgs + [{"role": "assistant", "content": text0}, {"role": "user", "content": bug + "\n\nPlease fix it and send the whole file again in one ```html code block."}]
        _, res1, m1 = round_(model, app, msgs1, os.path.join(base, "r1"))
        rec["r1"] = dict(bug=bug, target=fails[0]["id"] if fails else None, passed=res1["passed"], total=res1.get("total"), error=res1.get("error"),
                         failed=[c["id"] for c in res1.get("checks", []) if not c["ok"]], **m1)
    rec["cost"] = round(m0["cost"] + rec.get("r1", {}).get("cost", 0), 5)
    with open(out, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX); fh.write(json.dumps(rec) + "\n")
    r1 = rec.get("r1")
    print(f"{tag}: r0 {rec['r0']['passed']}/{rec['r0']['total']} fail={rec['r0']['failed']}" + (f" | r1 {r1['passed']}/{r1['total']} fail={r1['failed']}" if r1 else "") + f" ${rec['cost']:.3f}", flush=True)

if __name__ == "__main__": main()
