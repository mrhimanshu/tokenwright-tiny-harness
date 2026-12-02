# EP044 DATA: what post-quantum crypto costs (my runs, 2 Dec 2026)
Machine: Quill cloud, 4 vCPU x86_64 (shared host, CPU steal), OpenSSL 3.5.9 built from the official tarball, node 26.13.1 (OpenSSL 3.5.9). Raw: lab/speed.jsonl, lab/tls.jsonl, lab/filesign.jsonl, lab/sizes.json, lab/stack_check.txt; summary lab/summary.json.

## 1. Primitive speed (`openssl speed -elapsed`, one core, 3 rounds shuffled, median)
| alg | keygen/s | encaps or sign /s | decaps or verify /s |
|---|---|---|---|
| X25519 (ECDH) | — | 28,445 exchanges/s | — |
| ML-KEM-512 | 41,486 | 63,189 | 41,644 |
| ML-KEM-768 | 27,555 | 49,243 | 32,356 |
| ML-KEM-1024 | 18,081 | 36,848 | 24,251 |
| RSA-2048 | 22 | sign 3,609 | verify 55,317 |
| Ed25519 | — | 29,286 | 9,134 |
| ECDSA P-256 | — | 46,846 | 15,817 |
| ML-DSA-44 | 8,651 | 1,558 | 8,095 |
| ML-DSA-65 | 5,311 | 961 | 5,190 |
| ML-DSA-87 | 3,471 | 778 | 3,248 |
| SLH-DSA-SHA2-128s | 24 | 3.2 (≈ 312 ms each) | 3,574 |
| SLH-DSA-SHA2-128f | 1,672 | 73 (≈ 14 ms) | 1,192 |
| SLH-DSA-SHA2-256s | 28 | 1.8 (≈ 556 ms) | 1,374 |
Caveat: OpenSSL's ML-DSA is portable C; tuned (AVX2) builds sign faster. Numbers are this box only.

## 2. Sizes (bytes; public key = DER SubjectPublicKeyInfo)
X25519 pub 44 · ML-KEM-512/768/1024 pub 822/1,206/1,590, ciphertext 768/1,088/1,568 · RSA-2048 pub 294 sig 256 · Ed25519 sig 64 · ECDSA P-256 sig 71 · ML-DSA-44/65/87 pub 1,334/1,974/2,614, sig 2,420/3,309/4,627 · SLH-DSA-128s sig 7,856 (pub 50) · 128f sig 17,088 · 256s sig 29,792.
Cert sizes (leaf DER): ECDSA 469, RSA 863, ML-DSA-44 4,064, ML-DSA-65 5,593, SLH-128s 8,224, SLH-128f 17,456.

## 3. Real TLS 1.3 handshakes on loopback (openssl s_server sends leaf + intermediate; node client verifies vs root; 149 handshakes/run after 1 warm-up; 6 rounds shuffled; median of run medians)
| cert | key exchange | ClientHello B | client sent B | server sent B | median ms |
|---|---|---|---|---|---|
| ECDSA P-256 | X25519 | 230 | 315 | 1,289 | 1.77 |
| ECDSA P-256 | X25519MLKEM768 | 1,406 | 1,491 | 2,377 | 2.13 |
| ECDSA P-256 | MLKEM1024 | 1,758 | 1,843 | 2,826 | 1.81 |
| RSA-2048 | X25519 | 230 | 315 | 2,261 | 2.20 |
| RSA-2048 | X25519MLKEM768 | 1,406 | 1,491 | 3,349 | 2.25 |
| ML-DSA-44 | X25519 | 230 | 315 | 10,828 | 2.20 |
| ML-DSA-44 | X25519MLKEM768 | 1,406 | 1,491 | 11,916 | 2.31 |
| ML-DSA-65 | X25519 | 230 | 315 | 14,775 | 2.65 |
| ML-DSA-65 | X25519MLKEM768 | 1,406 | 1,491 | 15,863 | 3.67 (runs 2.86–5.63, noisy) |
| ML-DSA-65 | MLKEM1024 | 1,758 | 1,843 | 16,311 | 2.81 |
- Server bytes ECDSA+X25519 1,289 → ML-DSA-65+hybrid 15,863 = 12.3×.
- Hybrid key exchange alone: +1,176 B ClientHello, +1,088 B server; latency +0.04 to +0.36 ms (inside this machine's run-to-run noise).
- 14.6 KB = TCP initial window of 10 segments × 1,460 B (RFC 6928): 14,775 and 15,863 are over it → likely one extra round trip on a fresh connection. NOT measured (no root here to add network delay): arithmetic.
- SLH-DSA leaf certs: `s_server` "error setting certificate … unknown certificate type" (OpenSSL 3.5.9 has no TLS signature scheme for SLH-DSA) → lab/slh_tls_server_error.txt.

## 4. Signing a 20 MB release file (openssl pkeyutl -rawin, 3 runs, median, includes process start)
Ed25519 sign 0.078 s / verify 0.053 s / 64 B · ML-DSA-65 0.100 / 0.096 / 3,309 B · SLH-DSA-128s 0.356 / 0.059 / 7,856 B · SLH-DSA-128f 0.085 / 0.060 / 17,088 B. All verified OK.

## 5. Stack check: server that ONLY accepts X25519MLKEM768 (lab/stack_check.txt)
node 26.13.1 default → OK (X25519MLKEM768) · openssl 3.5.9 s_client → OK · system python3 (OpenSSL 3.0.22) → FAIL handshake failure · curl 7.88.1 (OpenSSL 3.0.22) → FAIL · system openssl 3.0.22 → FAIL. 3 of 5 tools on the same box can't connect.

## Their numbers (not mine)
Anthropic papers 30 Nov 2026 ("galactic"); CIRG: 2^1,000 quantum operations "far below its cost for the smallest parameter sets (ML-KEM-512 and ML-DSA-44)".
