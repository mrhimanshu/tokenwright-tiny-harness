"""Primitive speed: openssl speed (OpenSSL 3.5.9), 3 rounds, order shuffled per round, wall clock."""
import json, os, random, subprocess, sys, time
OSSL = "/tmp/ossl35/bin/openssl"
ENV = dict(os.environ, LD_LIBRARY_PATH="/tmp/ossl35/lib", OPENSSL_CONF="/dev/null")
ALGS = {  # name -> kind
    "ecdhx25519": "kex", "ML-KEM-512": "kem", "ML-KEM-768": "kem", "ML-KEM-1024": "kem", "rsa2048": "rsa",
    "ed25519": "sig6", "ecdsap256": "sig4", "ML-DSA-44": "sig", "ML-DSA-65": "sig", "ML-DSA-87": "sig",
    "SLH-DSA-SHA2-128s": "sig", "SLH-DSA-SHA2-128f": "sig", "SLH-DSA-SHA2-256s": "sig",
}
def run(a, secs):
    out = subprocess.run([OSSL, "speed", "-mr", "-elapsed", "-seconds", str(secs), a], env=ENV,
                         capture_output=True, text=True, timeout=600).stdout
    rec = {}
    for ln in out.splitlines():
        p = ln.split(":")
        if ln.startswith("+F5:"): rec["kex_per_s"] = float(p[3])
        elif ln.startswith("+F9:"): rec.update(keygen_per_s=float(p[2]), encaps_per_s=float(p[3]), decaps_per_s=float(p[4]))
        elif ln.startswith("+F10:"): rec.update(keygen_per_s=float(p[2]), sign_per_s=float(p[3]), verify_per_s=float(p[4]))
        elif ln.startswith("+F6:"): rec.update(sign_per_s=float(p[4]), verify_per_s=float(p[5]))
        elif ln.startswith("+F4:"): rec.update(sign_per_s=float(p[3]), verify_per_s=float(p[4]))
    return rec
out = open("speed.jsonl", "a")
for rnd in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
    order = list(ALGS); random.shuffle(order)
    for a in order:
        secs = 6 if a.endswith(("128s", "256s")) else 3
        t = time.time(); r = run(a, secs)
        r.update(alg=a, round=rnd, ts=t, steal=open("/proc/stat").readline().split()[8])
        out.write(json.dumps(r) + "\n"); out.flush(); print(rnd, a, r, flush=True)
