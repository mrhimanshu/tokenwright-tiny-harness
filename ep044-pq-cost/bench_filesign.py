"""Sign + verify a 20 MB 'release' file (the long-lived use case AlphaSignal suggests SLH-DSA for). 3 runs each, shuffled."""
import json, os, random, subprocess, time
OSSL = "/tmp/ossl35/bin/openssl"
ENV = dict(os.environ, LD_LIBRARY_PATH="/tmp/ossl35/lib", OPENSSL_CONF="/dev/null")
D = "/tmp/ep044_filesign"; os.makedirs(D, exist_ok=True)
f = f"{D}/release.tar"
if not os.path.exists(f): open(f, "wb").write(os.urandom(20 * 1024 * 1024))
ALGS = ["ED25519", "ML-DSA-65", "SLH-DSA-SHA2-128s", "SLH-DSA-SHA2-128f"]
for a in ALGS:
    if not os.path.exists(f"{D}/{a}.pem"):
        subprocess.run([OSSL, "genpkey", "-algorithm", a, "-out", f"{D}/{a}.pem"], env=ENV, check=True)
        subprocess.run([OSSL, "pkey", "-in", f"{D}/{a}.pem", "-pubout", "-out", f"{D}/{a}.pub"], env=ENV, check=True)
out = open("filesign.jsonl", "a")
for rnd in range(3):
    order = ALGS[:]; random.shuffle(order)
    for a in order:
        t = time.perf_counter()
        subprocess.run([OSSL, "pkeyutl", "-sign", "-rawin", "-inkey", f"{D}/{a}.pem", "-in", f, "-out", f"{D}/{a}.sig"], env=ENV, check=True)
        ts = time.perf_counter() - t; t = time.perf_counter()
        v = subprocess.run([OSSL, "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", f"{D}/{a}.pub", "-in", f, "-sigfile", f"{D}/{a}.sig"], env=ENV, capture_output=True, text=True)
        tv = time.perf_counter() - t
        r = dict(round=rnd, alg=a, sign_s=ts, verify_s=tv, ok="Success" in v.stdout, sig_bytes=os.path.getsize(f"{D}/{a}.sig"))
        out.write(json.dumps(r) + "\n"); out.flush(); print(r, flush=True)
