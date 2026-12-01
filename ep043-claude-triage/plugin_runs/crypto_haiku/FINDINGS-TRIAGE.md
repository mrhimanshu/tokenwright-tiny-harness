# Findings triage

Results for findings 1 to 5 of 5 in `./bandit.sarif` (from `Bandit`): 0 valid, 0 not checked, 5 not validated (F1, F2, F3, F4, F5).

This triage validated only the findings in the list. It did not search the code for other problems. "Valid" does not prove that a finding is real, or that it matters in your project. "Not validated" does not prove that the code is safe. The report's last section, "About this report", says how a finding is judged.

This triage offers no patches, because it found no valid finding.

## Not validated (5)

The verifiers can reject a real finding. This is more likely when the finding's text is short, so read the reasons below. If a reason says that the code was not found, start a new triage in the folder that the list's paths start from.

- **F1** `B324` at `testcode/BenchmarkTest00646.py:65`: `Use of weak MD5 hash for security. Consider usedforsecurity=False` (SARIF level `error`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): testcode/BenchmarkTest00646.py:48 overwrites bar with the constant 'a-Value', so attacker header input never reaches the MD5 at :65-66. The hash goes only to an unserved ./testfiles file, so no gain.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Line 48 overwrites bar with constant 'a-Value', so attacker input never reaches md5 (lines 65-66). The digest is written to testfiles/passwordFile.txt (lines 69-70), which nothing reads: no gain.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): testcode/BenchmarkTest00646.py:48 overwrites the header value with constant 'a-Value', so MD5 at line 65 never sees attacker data. The digest goes only to testfiles/passwordFile.txt, which nothing reads, so no gain.
- **F2** `B311` at `testcode/BenchmarkTest00562.py:52`: `Standard pseudo-random generators are not suitable for security/cryptographic purposes.` (SARIF level `note`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Line 52 uses random.random() on a public route that app.py ships. The token is handed to any requester (testcode/BenchmarkTest00562.py:59-65), and 'Welcome back' only greets (lines 54-57), so prediction gains nothing.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Line 62 echoes the value to the requester and line 54 only yields a greeting, so predictability gains nothing. Route is live and unauthenticated (app.py:27-32, testcode/BenchmarkTest00562.py:27-28).
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): testcode/BenchmarkTest00562.py:52 token is echoed to every requester (lines 54, 62) and gates only a greeting, so predicting it gains nothing. Nothing else reads mysession to grant access.
- **F3** `B324` at `testcode/BenchmarkTest00143.py:54`: `Use of weak SHA1 hash for security. Consider usedforsecurity=False` (SARIF level `error`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Sink at testcode/BenchmarkTest00143.py:54 is reachable by unauthenticated POST (app.py:29-32), but its digest only reaches testfiles/passwordFile.txt (lines 58-59), which no route reads (app.py:41 serves templates only). So the weak hash gives no gain.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): SHA1 digests attacker-supplied input that is never returned: testcode/BenchmarkTest00143.py:59 appends it to a file, :60-62 echo escaped input, and no code reads the file. No secret is exposed.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): Digest never leaves the server: testcode/BenchmarkTest00143.py:57-62 returns only escaped input, and nothing reads passwordFile.txt or serves testfiles (app.py:36-41), so gain fails. Code found at reported line; hashlib source unread.
- **F4** `B324` at `testcode/BenchmarkTest00489.py:54`: `Use of weak MD5 hash for security. Consider usedforsecurity=False` (SARIF level `error`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): testcode/BenchmarkTest00489.py:54 MD5-hashes the attacker's own header (line 31), and the digest only goes to testfiles/passwordFile.txt (lines 58-59), which nothing reads; the response omits it. No secret is exposed, so no gain.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): MD5 at testcode/BenchmarkTest00489.py:54 hashes only the caller's header; the output goes to ./testfiles/passwordFile.txt:58, which no route serves (app.py:36-41). Nothing reads or compares it, so MD5's weakness gives no gain.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): Digest covers only the attacker's own header (testcode/BenchmarkTest00489.py:31,54-55), appended to passwordFile.txt (:58-59) that nothing reads, so MD5 weakness gives no gain. Stdlib hashlib unread; judged from knowledge.
- **F5** `B311` at `testcode/BenchmarkTest00771.py:49`: `Standard pseudo-random generators are not suitable for security/cryptographic purposes.` (SARIF level `note`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Gain fails: the cookie is echoed to any requester (testcode/BenchmarkTest00771.py:59) and accepted back (:51), so the weak PRNG at :49 adds nothing. Present, ships and reachable hold (:49, app.py:27-32, :23-28).
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Gain is NO: the value returns to requesters (testcode/BenchmarkTest00771.py:59), and the match at :51 only prints a fixed welcome, so prediction gains nothing. Stdlib random not read; judged Mersenne Twister.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): testcode/BenchmarkTest00771.py:56-59 returns the token to any requester lacking a matching cookie, so predicting line 49 gains nothing. Present, ships via app.py:27-32, reachable unauthenticated; CPython random source unread.

## About this report

Three verifiers check each finding for a complete attack path. Each looks hardest at one question: can an attacker reach the code (REACHABILITY), does it matter (IMPACT), does something already stop it (DEFENSES)? Before its verdict each verifier also answers four questions: is the flaw there, does the code ship, can an untrusted party reach it, and does that party gain anything. A verifier that finds a path but answers NO to any of them counts as finding none. A finding is valid if at least two find such a path and the third also answers. It is not validated if at least two find none. Otherwise it is not checked. The severity after a valid finding's id comes from the verifiers that confirmed it. One more agent, the prioritize step, puts the valid findings in the order to fix them.
