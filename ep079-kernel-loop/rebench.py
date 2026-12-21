"""Fair re-benchmark of every correct kernel: shuffled order, R passes, each pass also times OpenBLAS + FMA peak.
-> rebench.jsonl (one row per measurement). usage: python rebench.py [passes]"""
import json, os, random, subprocess, glob, re
H = os.path.dirname(os.path.abspath(__file__)); PY = os.path.join(H, "../../.venv/bin/python")
R = int(os.sys.argv[1]) if len(os.sys.argv) > 1 else 5
rows = [json.loads(l) for l in open(os.path.join(H, "results.jsonl"))]
items = []
for d in rows:
    if d["stage"] != "ok": continue
    tag = f"{d['model'].split('-')[1]}_s{d['seed']}_r{d['round']}"
    exe = f"/tmp/rb_{tag}"
    if not os.path.exists(exe):
        subprocess.run(["gcc", "-O3", "-march=native", "-o", exe, f"{H}/driver.c", f"{H}/kernels/{tag}.c", "-lm"], check=True)
    items.append(("kernel", tag, [exe]))
for f in ["naive", "ikj"]:
    subprocess.run(["gcc", "-O3", "-march=native", "-o", f"/tmp/rb_{f}", f"{H}/driver.c", f"{H}/{f}.c", "-lm"], check=True)
items += [("base", "ikj", ["/tmp/rb_ikj"]), ("blas", "openblas", [PY, f"{H}/blas_ref.py"]), ("peak", "peak", [f"{H}/peak"])]
out = open(os.path.join(H, "rebench.jsonl"), "a")
for p in range(R):
    order = items[:]; random.Random(p).shuffle(order)
    for kind, tag, cmd in order:
        for n in (1024, 2048):
            if kind == "peak" and n == 2048: continue
            c = cmd + ([str(n)] if kind != "peak" else [])
            r = subprocess.run(c, capture_output=True, text=True, timeout=300)
            d = json.loads(r.stdout.strip().splitlines()[-1])
            g = d.get("gflops") or d.get("openblas_gflops") or d.get("peak_gflops")
            out.write(json.dumps(dict(kind=kind, tag=tag, n=n, p=p, gflops=g, ok=d.get("ok", True))) + "\n"); out.flush()
    print("pass", p, "done", flush=True)
