# EP044 · What post-quantum crypto actually costs (OpenSSL 3.5.9, measured)

Video: Tokenwright EP044. After Anthropic's "galactic" quantum attack papers (30 Nov 2026) the advice was: keep migrating, go hybrid, add SLH-DSA. These scripts measure what each costs.

Needs OpenSSL >= 3.5 at /tmp/ossl35 (built from the official release tarball, see env.sh) and node >= 24 (bundled OpenSSL 3.5).

| script | what |
|---|---|
| `bench_speed.py` | `openssl speed` for X25519, ML-KEM-512/768/1024, RSA-2048, Ed25519, ECDSA P-256, ML-DSA-44/65/87, SLH-DSA 128s/128f/256s; 3 shuffled rounds |
| `sizes.py` | public key, ciphertext and signature sizes |
| `make_certs.sh` | root → intermediate → leaf chains per signature algorithm (test keys, 30 days) |
| `tls_bench.py` + `tls_client.mjs` | real TLS 1.3 handshakes: 4 cert types × 3 groups (X25519, X25519MLKEM768, MLKEM1024), bytes + latency |
| `bench_filesign.py` | sign/verify a 20 MB file with Ed25519, ML-DSA-65, SLH-DSA |
| `stack_check.sh` | **run this on your own machine**: which clients can connect to a server that ONLY accepts X25519MLKEM768 |

Results: DATA.md and summary.json. One 4 vCPU shared cloud box, so treat latency as ±0.5 ms.
