"""Run every package's tests: python3 run_tests.py"""
import os, subprocess, sys
total = 0
for p in sorted(d for d in os.listdir(".") if os.path.isfile(os.path.join(d, "run_tests.py"))):
    r = subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=p, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONUNBUFFERED": "1"})
    out = r.stdout.strip().splitlines()
    n = int(out[-1].split()[0]) if out and out[-1].endswith("failed") else 1
    total += n
    print(f"== {p}: {n} failed")
    for l in out[:-1]:
        print("   " + l)
print(f"TOTAL: {total} failed")
sys.exit(1 if total else 0)
