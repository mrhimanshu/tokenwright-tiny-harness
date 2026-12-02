"""Real TLS 1.3 handshakes on loopback: 6 cert chains x 3 key-exchange groups, 3 rounds, shuffled per round.
Server: openssl 3.5.9 s_server (sends leaf + intermediate). Client: node 26 (OpenSSL 3.5.9), full verify against the root.
Bytes from openssl s_client ('SSL handshake has read X bytes and written Y bytes') + ClientHello length from -msg."""
import json, os, random, re, subprocess, sys, time
OSSL = "/tmp/ossl35/bin/openssl"
ENV = dict(os.environ, LD_LIBRARY_PATH="/tmp/ossl35/lib", OPENSSL_CONF="/dev/null")
CERTS = ["ecdsa-p256", "rsa-2048", "ml-dsa-44", "ml-dsa-65"]  # SLH-DSA leaf certs: s_server "unknown certificate type" (slh_tls_server_error.txt)
GROUPS = ["X25519", "X25519MLKEM768", "MLKEM1024"]
port = 44400
def bytes_probe(port, g, c):
    p = subprocess.run([OSSL, "s_client", "-connect", f"127.0.0.1:{port}", "-servername", "localhost", "-groups", g,
                        "-CAfile", f"certs/{c}.root.pem", "-verify_return_error", "-tls1_3", "-msg", "-no_ign_eof"],
                       input="", env=ENV, capture_output=True, text=True, timeout=60).stdout
    m = re.search(r"SSL handshake has read (\d+) bytes and written (\d+) bytes", p)
    if not m:
        raise RuntimeError(f"probe failed {c} {g}: " + p[-600:])
    ch = re.search(r">>> TLS 1.3, Handshake \[length ([0-9a-f]+)\], ClientHello", p)
    ok = "Verify return code: 0 (ok)" in p
    return dict(read=int(m[1]), written=int(m[2]), clienthello=int(ch[1], 16), verify_ok=ok)
out = open("tls.jsonl", "a")
for rnd in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
    conds = [(c, g) for c in CERTS for g in GROUPS]; random.shuffle(conds)
    for c, g in conds:
        port += 1
        srv = subprocess.Popen([OSSL, "s_server", "-accept", str(port), "-cert", f"certs/{c}.leaf.pem", "-key", f"certs/{c}.leaf.key",
                                "-cert_chain", f"certs/{c}.int.pem", "-groups", g, "-tls1_3", "-quiet"], env=ENV,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.7)
        try:
            for attempt in range(4):
                try:
                    b = bytes_probe(port, g, c); break
                except RuntimeError as e:
                    print("retry", attempt, str(e)[:300], flush=True); time.sleep(1.5)
            else:
                raise RuntimeError(f"probe failed 4x {c} {g}")
            cl = json.loads(subprocess.run(["node", "tls_client.mjs", str(port), g, f"certs/{c}.root.pem", "150", "6000"],
                                           capture_output=True, text=True, timeout=120).stdout)
        finally:
            srv.kill(); srv.wait()
        ms = sorted(cl["ms"][1:])  # drop the first (warm-up) connection
        rec = dict(round=rnd, cert=c, group=g, **b, n=len(ms), negotiated=cl["negotiated"], median_ms=ms[len(ms)//2],
                   p90_ms=ms[int(len(ms)*0.9)], mean_ms=sum(ms)/len(ms), ms=cl["ms"], ts=time.time())
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(rnd, c, g, b, rec["n"], round(rec["median_ms"], 2), flush=True)
