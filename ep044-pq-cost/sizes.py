"""Measure public key / ciphertext / signature sizes with the openssl CLI."""
import json, os, subprocess, tempfile
OSSL = "/tmp/ossl35/bin/openssl"
ENV = dict(os.environ, LD_LIBRARY_PATH="/tmp/ossl35/lib", OPENSSL_CONF="/dev/null")
def sh(*a, **k): return subprocess.run([OSSL, *a], env=ENV, check=True, capture_output=True, **k)
d = tempfile.mkdtemp(); res = []
gen = {"X25519": ["-algorithm", "X25519"], "ML-KEM-512": ["-algorithm", "ML-KEM-512"], "ML-KEM-768": ["-algorithm", "ML-KEM-768"],
       "ML-KEM-1024": ["-algorithm", "ML-KEM-1024"], "RSA-2048": ["-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048"],
       "Ed25519": ["-algorithm", "ED25519"], "ECDSA-P256": ["-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256"],
       "ML-DSA-44": ["-algorithm", "ML-DSA-44"], "ML-DSA-65": ["-algorithm", "ML-DSA-65"], "ML-DSA-87": ["-algorithm", "ML-DSA-87"],
       "SLH-DSA-SHA2-128s": ["-algorithm", "SLH-DSA-SHA2-128s"], "SLH-DSA-SHA2-128f": ["-algorithm", "SLH-DSA-SHA2-128f"],
       "SLH-DSA-SHA2-256s": ["-algorithm", "SLH-DSA-SHA2-256s"]}
open(f"{d}/msg", "wb").write(b"x" * 32)
for name, g in gen.items():
    k = f"{d}/{name}.pem"; sh("genpkey", *g, "-out", k); sh("pkey", "-in", k, "-pubout", "-outform", "DER", "-out", f"{d}/pub.der")
    r = {"alg": name, "pub_der_bytes": os.path.getsize(f"{d}/pub.der")}
    if name.startswith("ML-KEM"):
        sh("pkeyutl", "-encap", "-inkey", k, "-out", f"{d}/ct", "-secret", f"{d}/ss"); r["ciphertext_bytes"] = os.path.getsize(f"{d}/ct")
    elif name not in ("X25519",):
        sh("pkeyutl", "-sign", "-inkey", k, "-in", f"{d}/msg", "-out", f"{d}/sig", *(["-rawin"] if not name.startswith(("RSA", "ECDSA")) else []))
        r["signature_bytes"] = os.path.getsize(f"{d}/sig")
    res.append(r); print(r)
json.dump(res, open("sizes.json", "w"), indent=1)
