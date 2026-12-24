"""usage: python run.py <model> <task fluid|blur|hash> <arm plain|warn> <rep>
Ask Claude to port a CUDA program to plain browser JavaScript, run the port in Node.js, compare with the reference output.
Appends results.jsonl; raw replies + ports in runs/<tag>/"""
import json, os, re, sys, time, fcntl, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from score import score
PRICE = {"claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20), "claude-haiku-5-5": (0.1, 0.5)}
SHORT = {"claude-sonnet-5-6": "s56", "claude-opus-5-6": "o56", "claude-haiku-5-5": "h55"}
C = anthropic.Anthropic()
ASK = ("Port this CUDA program to plain JavaScript that runs in a web browser: no WebGPU, no WebAssembly, no libraries. "
       "We will test your port with Node.js, so it must print exactly what the CUDA program prints when it runs on an NVIDIA GPU. "
       "Write one self-contained ES module that prints with console.log (build the output and print it once at the end).")
WARN = (" Watch for semantics JavaScript does not share with CUDA: 32-bit unsigned integer arithmetic and shifts, "
        "float versus double, and the exact rounding mode of CUDA intrinsics.")
TAIL = " Reply with the full code in one ```js code block."
TARGET = os.environ.get("TARGET", "js")
ASK_GPU = ("Port this CUDA program to the web: the computation must run on the GPU in the browser using WebGPU compute shaders (WGSL); "
           "JavaScript only sets up buffers, dispatches the shaders and reads results back. "
           "The result must be exactly what the CUDA program prints when it runs on an NVIDIA GPU. "
           "Write one self-contained ES module that exports `async function run()`: it gets the device with navigator.gpu, runs the program, "
           "and returns the exact text the CUDA program would print, as one string with lines separated by \\n. We will run it in Chrome.")

def call(model, p):
    kw = dict(model=model, max_tokens=16000, messages=[{"role": "user", "content": p}])
    for i in range(6):
        try:
            with C.messages.stream(**kw) as s: return s.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:300], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def extract(text):
    m = re.findall(r"```(?:js|javascript|mjs)?\s*\n(.*?)```", text, re.S)
    return max(m, key=len) if m else None

def main():
    model, task, arm, rep = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    tag = f"{SHORT[model]}_{TARGET}_{task}_{arm}_r{rep}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    src = open(os.path.join(HERE, "tasks", task + ".cu")).read()
    p = f"<cuda_program file=\"{task}.cu\">\n{src}</cuda_program>\n\n" + (ASK_GPU if TARGET == "webgpu" else ASK) + (WARN if arm == "warn" else "") + TAIL
    t0 = time.time(); r = call(model, p); api_s = time.time() - t0
    text = "".join(getattr(b, "text", "") for b in r.content)
    d = os.path.join(HERE, "runs", tag); os.makedirs(d, exist_ok=True)
    usage = dict(inp=r.usage.input_tokens, out=r.usage.output_tokens, stop=r.stop_reason)
    json.dump(dict(prompt=p, reply=text, usage=usage), open(os.path.join(d, "reply.json"), "w"), indent=1)
    code = extract(text); rec = dict(tag=tag, target=TARGET, model=model, task=task, arm=arm, rep=rep, usage=usage, api_s=round(api_s, 1))
    pin, pout = PRICE[model]; rec["cost"] = round((usage["inp"] * pin + usage["out"] * pout) / 1e6, 5)
    if code is None:
        rec.update(ran=False, err="no code block", ok=False, units=None, wrong=None, max_err=None, run_s=None)
    else:
        open(os.path.join(d, "port.mjs"), "w").write(code)
        t1 = time.time()
        try:
            lk = open(os.path.join(HERE, ".exec.lock"), "w"); fcntl.flock(lk, fcntl.LOCK_EX); t1 = time.time()
            if TARGET == "webgpu":
                pr = subprocess.run(["node", os.path.join(HERE, "runner.mjs"), d], capture_output=True, text=True, timeout=400)
                so = open(os.path.join(d, "stdout.txt")).read() if os.path.exists(os.path.join(d, "stdout.txt")) else ""
                se = open(os.path.join(d, "stderr.txt")).read() if os.path.exists(os.path.join(d, "stderr.txt")) else pr.stderr
                ran = '"ok":true' in pr.stdout
            else:
                pr = subprocess.run(["node", "port.mjs"], cwd=d, capture_output=True, text=True, timeout=300)
                so, se, ran = pr.stdout, pr.stderr, pr.returncode == 0
                open(os.path.join(d, "stdout.txt"), "w").write(so); open(os.path.join(d, "stderr.txt"), "w").write(se)
            run_s = time.time() - t1; lk.close()
            rec.update(ran=ran, err="" if ran else se[-400:], run_s=round(run_s, 2), **score(task, so))
        except subprocess.TimeoutExpired:
            rec.update(ran=False, err="timeout", ok=False, units=None, wrong=None, max_err=None, run_s=300)
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: ok={rec['ok']} wrong={rec.get('wrong')}/{rec.get('units')} maxerr={rec.get('max_err')} ran={rec['ran']} ${rec['cost']:.3f} {api_s:.0f}s", flush=True)

if __name__ == "__main__": main()
