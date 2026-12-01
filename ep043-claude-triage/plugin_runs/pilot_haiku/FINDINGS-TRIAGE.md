# Findings triage

Results for findings 1 to 2 of 2 in `./bandit.sarif` (from `Bandit`): 1 valid (F1), 0 not checked, 1 not validated (F2).

This triage validated only the findings in the list. It did not search the code for other problems. "Valid" does not prove that a finding is real, or that it matters in your project. "Not validated" does not prove that the code is safe. The report's last section, "About this report", says how a finding is judged.

Patches are not available, because git could not name a commit for this folder, or could not tell whether the checkout has uncommitted changes. To get patches, start a triage where git can tell both.

## Valid, in the order to fix them (1)

1. **F1** HIGH: `B603` at `testcode/BenchmarkTest00511.py:57`: `subprocess call - check for execution of untrusted input.` (SARIF level `note`, from `Bandit`)
     - 3 of 3 verifiers found a complete attack path.
     - `testcode/BenchmarkTest00511.py:1` could excuse this flaw. The triage took that into account and reports it anyway: The benchmark header frames the app as intentionally vulnerable, but that purpose excuses nothing, so the flaw is rated as in a program expected to be safe.
     - CWE id: CWE-78
     - Why this priority: Sole finding; unauthenticated header value is interpolated into sh -c (line 55), so this is real OS command injection, not just a B603 note.
     - A verifier's reasoning (REACHABILITY, TRUE_POSITIVE): Header BenchmarkTest00511 (testcode/BenchmarkTest00511.py:31) reaches sh -c via f"echo {bar}" at lines 55-57, which is OS command injection, and app.py has no request guard. Default app.run() binds loopback (Flask source not under pilot_h, unread), so HIGH.
     - A verifier's reasoning (IMPACT, TRUE_POSITIVE): Header value reaches sh -c unescaped (testcode/BenchmarkTest00511.py:31,42,55) and subprocess.run at :57: unauthenticated OS command injection, CWE-78, no guard found. Flask's default bind is localhost (app.py:52 bare run()), so HIGH.
     - A verifier's reasoning (DEFENSES, TRUE_POSITIVE): OS command injection (CWE-78): header at testcode/BenchmarkTest00511.py:31 reaches sh -c at :55 and subprocess.run at :57 unguarded. app.py:27-32 loads it; default app.run() binds loopback (Flask source unread).

## Not validated (1)

The verifiers can reject a real finding. This is more likely when the finding's text is short, so read the reasons below. If a reason says that the code was not found, start a new triage in the folder that the list's paths start from.

- **F2** `B317` at `testcode/BenchmarkTest00204.py:49`: `Using xml.sax.make_parser to parse untrusted XML data is known to be vulnerable to XML attacks. Replace xml.sax.make_parser with its defusedxml equivalent function or make sure defusedxml.defuse_stdlib() is called` (SARIF level `warning`, from `Bandit`)
     - 1 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Default parser (testcode/BenchmarkTest00204.py:49) loads no external entities; output echoes only the attacker's own text (:54-65). Entity-expansion slowdown is capped by libexpat; app.py:52 serves one localhost user by default; libraries unread.
     - A verifier's reasoning (IMPACT, TRUE_POSITIVE): Form input reaches minidom parseString with entity expansion on, no defusedxml (testcode/BenchmarkTest00204.py:31,49-52). XXE is off by default, but expansion feeds a per-character loop (helpers/utils.py:46-48): bounded DoS, not file read.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): XML attacks are closed by defaults: testcode/BenchmarkTest00204.py:49 parses with stdlib no-external-entity defaults and capped expansion (CPython 3.7.1+, libexpat 2.4+; library source unread). Nothing under pilot_h sets features or calls defusedxml.

## About this report

Three verifiers check each finding for a complete attack path. Each looks hardest at one question: can an attacker reach the code (REACHABILITY), does it matter (IMPACT), does something already stop it (DEFENSES)? Before its verdict each verifier also answers four questions: is the flaw there, does the code ship, can an untrusted party reach it, and does that party gain anything. A verifier that finds a path but answers NO to any of them counts as finding none. A finding is valid if at least two find such a path and the third also answers. It is not validated if at least two find none. Otherwise it is not checked. The severity after a valid finding's id comes from the verifiers that confirmed it. One more agent, the prioritize step, puts the valid findings in the order to fix them.
