"""usage: python run_loop.py <model> <seed> [rounds]   -> appends results.jsonl, kernels/<model>_s<seed>_r<k>.c
The Etched/OpenAI loop, scaled to one CPU core: docs -> write kernel -> compile -> check -> time -> revise."""
import json, os, re, subprocess, sys, time, threading, fcntl
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
PRICE = {"haiku": (1.0, 5.0), "sonnet": (3.0, 15.0), "opus": (5.0, 25.0)}  # $/M tokens, list (upper bound)
PEAK = 271.0; BLAS = 206.5
DOC = open(os.path.join(HERE, "docs.md")).read()
BAN = re.compile(r"pthread|omp\.h|#pragma\s+omp|fork\s*\(|system\s*\(|exec[lv]|popen|dlopen|cblas|mkl|openblas|clone\s*\(")
C = anthropic.Anthropic()

def bench(src, tag):
    kd = os.path.join(HERE, "kernels"); os.makedirs(kd, exist_ok=True)
    cf = os.path.join(kd, tag + ".c"); open(cf, "w").write(src)
    if BAN.search(src): return {"stage": "banned", "msg": "uses a banned API (threads/processes/BLAS)"}
    exe = f"/tmp/ep079_{tag}"
    r = subprocess.run(["gcc", "-O3", "-march=native", "-o", exe, os.path.join(HERE, "driver.c"), cf, "-lm"],
                       capture_output=True, text=True, timeout=120)
    if r.returncode: return {"stage": "compile", "msg": r.stderr[-1500:]}
    with open("/tmp/ep079_bench.lock", "w") as lk:          # one timing at a time across all runs
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            r = subprocess.run(["nice", "-n", "0", exe], capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            return {"stage": "timeout", "msg": "killed after 90 s"}
    if r.returncode: return {"stage": "crash", "msg": f"exit {r.returncode} {r.stderr[-500:]}"}
    try: d = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return {"stage": "crash", "msg": r.stdout[-300:]}
    if not d["ok"]: return {"stage": "wrong", "msg": f"wrong result at n={d['fail_n']} (max rel err {d['maxerr']:.3g})"}
    return {"stage": "ok", "gflops": d["gflops"], "pct_peak": round(100 * d["gflops"] / PEAK, 1)}

def fb(res):
    if res["stage"] == "ok": return f"Correct. {res['gflops']:.1f} GFLOPS = {res['pct_peak']}% of the {PEAK:.0f} GFLOPS peak."
    return f"FAILED ({res['stage']}): {res['msg']}"

def ask(model, msgs):
    for i in range(5):
        try:
            with C.messages.stream(model=model, max_tokens=32000, system=DOC, messages=msgs) as s:
                return s.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:200], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def main():
    model, seed = sys.argv[1], int(sys.argv[2]); rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    short = next(k for k in PRICE if k in model); out = os.path.join(HERE, "results.jsonl")
    done = [json.loads(l) for l in open(out)] if os.path.exists(out) else []
    done = [d for d in done if d["model"] == model and d["seed"] == seed]
    hist, best = [], None
    for d in done:
        hist.append(d)
        if d["stage"] == "ok" and (best is None or d["gflops"] > best["gflops"]): best = d
    for k in range(len(done) + 1, rounds + 1):
        if k == 1:
            user = "Write the first version of sgemm.c. Reply with the complete file in one ```c block."
        else:
            last = hist[-1]
            lines = [f"Round {h['round']}: {fb(h)}" for h in hist]
            user = ("Results so far:\n" + "\n".join(lines) + "\n\n")
            if best: user += f"Your best kernel so far (round {best['round']}, {best['gflops']:.1f} GFLOPS):\n```c\n{best['code']}\n```\n\n"
            if last is not best: user += f"Your last attempt (round {last['round']}): {fb(last)}\n```c\n{last['code']}\n```\n\n"
            user += (f"This is round {k} of {rounds}. Write an improved version. Reply with the complete file in one ```c block.")
        t0 = time.time(); r = ask(model, [{"role": "user", "content": user}])
        text = "".join(getattr(b, "text", "") for b in r.content)
        m = re.findall(r"```(?:c|C)?\n(.*?)```", text, re.S); code = max(m, key=len) if m else ""
        res = bench(code, f"{short}_s{seed}_r{k}") if code else {"stage": "nocode", "msg": "no ```c block found"}
        pin, pout = PRICE[short]; u = r.usage
        cost = (u.input_tokens * pin + u.output_tokens * pout) / 1e6
        rec = dict(model=model, seed=seed, round=k, **res, in_tok=u.input_tokens, out_tok=u.output_tokens, stop=r.stop_reason,
                   cost=round(cost, 4), api_secs=round(time.time() - t0, 1), code=code, reply=text[:4000])
        open(out, "a").write(json.dumps(rec) + "\n"); hist.append(rec)
        if res["stage"] == "ok" and (best is None or res["gflops"] > best["gflops"]): best = rec
        print(f"{short} s{seed} r{k}: {fb(res)[:160]} | out {u.output_tokens} ${cost:.3f}", flush=True)

if __name__ == "__main__": main()
