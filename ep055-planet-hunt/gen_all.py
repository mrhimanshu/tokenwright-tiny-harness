import subprocess, os
S = {"bright": 100, "faint": 200, "empty": 300}
for k, s0 in S.items():
    for i in range(1, 7):
        d = f"skies/{k}_{i}"
        if not os.path.exists(d + "/frames.npy"):
            subprocess.run([".venv-lab/bin/python", "make_sky.py", d, k, str(s0 + i)], check=True, capture_output=True)
