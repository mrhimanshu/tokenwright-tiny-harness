# Findings triage

Results for findings 1 to 2 of 2 in `./bandit.sarif` (from `Bandit`): 1 valid (F1), 0 not checked, 1 not validated (F2).

This triage validated only the findings in the list. It did not search the code for other problems. "Valid" does not prove that a finding is real, or that it matters in your project. "Not validated" does not prove that the code is safe. The report's last section, "About this report", says how a finding is judged.

Patches are not available, because git could not name a commit for this folder, or could not tell whether the checkout has uncommitted changes. To get patches, start a triage where git can tell both.

## Valid, in the order to fix them (1)

1. **F1** HIGH: `B603` at `testcode/BenchmarkTest00511.py:57`: `subprocess call - check for execution of untrusted input.` (SARIF level `note`, from `Bandit`)
     - 3 of 3 verifiers found a complete attack path.
     - `testcode/BenchmarkTest00511.py:1` could excuse this flaw. The triage took that into account and reports it anyway: The file is part of the OWASP Benchmark, which is vulnerable on purpose, but that purpose excuses nothing, so the flaw is judged as if people ran this app and expected it to be safe.
     - CWE id: CWE-78
     - Why this priority: Only finding. An unauthenticated remote request's BenchmarkTest00511 header reaches `sh -c "echo {bar}"` in testcode/BenchmarkTest00511.py line 57 with no sanitization, so it gives command execution.
     - A verifier's reasoning (REACHABILITY, TRUE_POSITIVE): Unauthenticated HTTP header BenchmarkTest00511 (testcode/BenchmarkTest00511.py:31) is put into f"echo {bar}" (line 55) and run via sh -c at line 57; no sanitization, and app.py:27-32 registers the route. This is OS command injection (CWE-78), and helpers/utils.py:71 returns the command output to the caller.
     - A verifier's reasoning (IMPACT, TRUE_POSITIVE): OS command injection (CWE-78, not just B603's stock text): the unauthenticated request header read at testcode/BenchmarkTest00511.py:31 survives the pop(0) list shuffle (lines 37-42) and goes into f"echo {bar}" run via sh -c at lines 55-57, with output returned at line 59. app.py:27-32 loads it. The Flask default bind is localhost, so HIGH, not CRITICAL.
     - A verifier's reasoning (DEFENSES, TRUE_POSITIVE): The BenchmarkTest00511 request header reaches f"echo {bar}" run via sh -c at testcode/BenchmarkTest00511.py:55-57, so it is OS command injection with no sanitiser. app.py:27-32 loads and registers the route. escape_for_html (helpers/utils.py:71) escapes only the output.

## Not validated (1)

The verifiers can reject a real finding. This is more likely when the finding's text is short, so read the reasons below. If a reason says that the code was not found, start a new triage in the folder that the list's paths start from.

- **F2** `B317` at `testcode/BenchmarkTest00204.py:49`: `Using xml.sax.make_parser to parse untrusted XML data is known to be vulnerable to XML attacks. Replace xml.sax.make_parser with its defusedxml equivalent function or make sure defusedxml.defuse_stdlib() is called` (SARIF level `warning`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Unauthenticated form input reaches xml.sax.make_parser at testcode/BenchmarkTest00204.py:49-52, but stdlib defaults (not read here) disable external entities and modern libexpat caps expansion, so no file read, SSRF or DoS gain. Output is escaped at line 64.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): testcode/BenchmarkTest00204.py:49-52 parses form XML with a default xml.sax parser, and no setFeature call enables external entities (none in repo). Flask 3.1.0 (requirements.txt:24) needs Python 3.9+, where stdlib disables external general entities by default (not read). Entity expansion is bounded by expat (not read).
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): Line 49 uses a default stdlib make_parser: external entities and DTD retrieval are off since Python 3.7.1 (Flask 3.1.0 needs 3.9+), and expat 2.4.1+ caps entity expansion. Output is escaped (helpers/utils.py:42). I did not read stdlib source.

## About this report

Three verifiers check each finding for a complete attack path. Each looks hardest at one question: can an attacker reach the code (REACHABILITY), does it matter (IMPACT), does something already stop it (DEFENSES)? Before its verdict each verifier also answers four questions: is the flaw there, does the code ship, can an untrusted party reach it, and does that party gain anything. A verifier that finds a path but answers NO to any of them counts as finding none. A finding is valid if at least two find such a path and the third also answers. It is not validated if at least two find none. Otherwise it is not checked. The severity after a valid finding's id comes from the verifiers that confirmed it. One more agent, the prioritize step, puts the valid findings in the order to fix them.
