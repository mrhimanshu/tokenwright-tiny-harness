import json, statistics as st, collections
S = {"machine": "Quill cloud, 4 vCPU x86_64 (shared, CPU steal), OpenSSL 3.5.9 (built from source) + node 26.13.1", "date": "2026-12-02"}
sp = collections.defaultdict(list)
for l in open("speed.jsonl"): r = json.loads(l); sp[r["alg"]].append(r)
S["speed_median_per_s"] = {a: {k: round(st.median([r[k] for r in rs]), 1) for k in rs[0] if k.endswith("_per_s")} for a, rs in sp.items()}
S["speed_runs"] = {a: len(rs) for a, rs in sp.items()}
S["sizes"] = json.load(open("sizes.json"))
tl = collections.defaultdict(list)
for l in open("tls.jsonl"): r = json.loads(l); tl[(r["cert"], r["group"])].append(r)
S["tls"] = [dict(cert=c, group=g, runs=len(rs), handshakes_per_run=rs[0]["n"], median_ms=round(st.median([r["median_ms"] for r in rs]), 3),
                 run_medians=[round(r["median_ms"], 3) for r in rs], server_bytes=rs[0]["read"], client_bytes=rs[0]["written"],
                 clienthello=rs[0]["clienthello"], verify_ok=all(r["verify_ok"] for r in rs), negotiated=rs[0]["negotiated"],
                 bytes_stable=len({r["read"] for r in rs}) == 1) for (c, g), rs in sorted(tl.items())]
fs = collections.defaultdict(list)
for l in open("filesign.jsonl"): r = json.loads(l); fs[r["alg"]].append(r)
S["filesign_20MB"] = {a: dict(runs=len(rs), sign_s=round(st.median([r["sign_s"] for r in rs]), 3), verify_s=round(st.median([r["verify_s"] for r in rs]), 3),
                              sig_bytes=rs[0]["sig_bytes"], all_ok=all(r["ok"] for r in rs)) for a, rs in fs.items()}
S["stack_check"] = open("stack_check.txt").read().strip().splitlines()
S["slh_dsa_tls"] = open("slh_tls_server_error.txt").read().strip().splitlines()
json.dump(S, open("summary.json", "w"), indent=1)
for t in S["tls"]: print(t["cert"], t["group"], t["median_ms"], t["run_medians"], t["server_bytes"], t["client_bytes"], t["clienthello"], t["bytes_stable"])
print(S["filesign_20MB"])
