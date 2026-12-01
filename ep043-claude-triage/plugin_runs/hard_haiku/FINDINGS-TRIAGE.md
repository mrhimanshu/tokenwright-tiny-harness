# Findings triage

Results for findings 1 to 12 of 12 in `./bandit.sarif` (from `Bandit`): 3 valid (F5, F7, F8), 0 not checked, 9 not validated (F4, F10, F1, F2, F3, F6, F9, F11, F12).

This triage validated only the findings in the list. It did not search the code for other problems. "Valid" does not prove that a finding is real, or that it matters in your project. "Not validated" does not prove that the code is safe. The report's last section, "About this report", says how a finding is judged.

Patches are not available, because git could not name a commit for this folder, or could not tell whether the checkout has uncommitted changes. To get patches, start a triage where git can tell both.

## Valid, in the order to fix them (3)

1. **F5** HIGH: `B307` at `testcode/BenchmarkTest00891.py:49`: `Use of possibly insecure function - consider using safer ast.literal_eval.` (SARIF level `warning`, from `Bandit`)
     - 3 of 3 verifiers found a complete attack path.
     - `testcode/BenchmarkTest00891.py:1` could excuse this flaw. The triage took that into account and reports it anyway: The OWASP Benchmark header frames this file as a test case, but app.py:29-32 loads it into the served application, so that framing excuses nothing.
     - CWE id: CWE-95
     - Why this priority: Unauthenticated query parameter goes straight into eval() on a registered route; no shell quoting needed, so simplest of the three to exploit.
     - A verifier's reasoning (REACHABILITY, TRUE_POSITIVE): Query parameter reaches eval unfiltered: testcode/BenchmarkTest00891.py:34,44-45,49; route loaded by app.py:29-32. Unauthenticated code injection (CWE-95); app.run() default localhost bind (app.py:52) limits reach to local users or a victim's browser.
     - A verifier's reasoning (IMPACT, TRUE_POSITIVE): Code injection: query parameter (testcode/BenchmarkTest00891.py:34) reaches eval(bar) at line 49 unsanitized via lines 44-45. Default Flask localhost bind (Flask source not read) limits reach to local access or victim browsers.
     - A verifier's reasoning (DEFENSES, TRUE_POSITIVE): Query param reaches eval(bar) at BenchmarkTest00891.py:34,44-49 with no hook or guard; app.py:27-32 serves it. configparser library not read. Unauthenticated RCE, localhost bind by default: HIGH.
2. **F7** HIGH: `B602` at `testcode/BenchmarkTest00168.py:60`: `subprocess call with shell=True identified, security issue.` (SARIF level `error`, from `Bandit`)
     - 3 of 3 verifiers found a complete attack path.
     - `testcode/BenchmarkTest00168.py:2` could excuse this flaw. The triage took that into account and reports it anyway: The header calls this the OWASP Benchmark, a deliberately vulnerable suite, but a project that is vulnerable on purpose excuses nothing, so the flaw is judged as if the app were expected to be safe.
     - CWE id: CWE-78
     - Why this priority: Unauthenticated form field is interpolated into a shell=True command; one fix with F8 (argv, no shell string) covers both, so fix them together.
     - A verifier's reasoning (REACHABILITY, TRUE_POSITIVE): Command injection (CWE-78): form param reaches shell=True at testcode/BenchmarkTest00168.py:60 via line 40 (CWE-78), live through app.py:27-32. Unauthenticated; Flask's default localhost bind (library source unread) leaves local and victim-browser reach.
     - A verifier's reasoning (IMPACT, TRUE_POSITIVE): Form input (testcode/BenchmarkTest00168.py:31,40) is concatenated into a shell string run with shell=True (:57,60): unauthenticated OS command injection, CWE-78. HIGH severity: default loopback bind (app.py:52) limits reach to local or drive-by.
     - A verifier's reasoning (DEFENSES, TRUE_POSITIVE): Command injection (CWE-78): form value at testcode/BenchmarkTest00168.py:31 reaches shell=True at :60 unescaped (:40, :57). Auto-registered by app.py:27-32; default localhost bind (app.py:52) limits reach to local users or a browser lure.
3. **F8** HIGH: `B603` at `testcode/BenchmarkTest00165.py:57`: `subprocess call - check for execution of untrusted input.` (SARIF level `note`, from `Bandit`)
     - 3 of 3 verifiers found a complete attack path.
     - `testcode/BenchmarkTest00165.py:1` could excuse this flaw. The triage took that into account and reports it anyway: The header names the OWASP Benchmark, a deliberately vulnerable project, but that purpose excuses nothing, so the flaw is judged as if the app were expected to be safe.
     - CWE id: CWE-78
     - Why this priority: Same form-field injection via sh -c as F7, needing sh on PATH; the shared fix with F7 covers it, so fix alongside F7.
     - A verifier's reasoning (REACHABILITY, TRUE_POSITIVE): Unauthenticated form value is interpolated into sh -c at testcode/BenchmarkTest00165.py:55 and executed at :57: OS command injection (CWE-78). No guard found; app.py:29-32 registers the route at startup.
     - A verifier's reasoning (IMPACT, TRUE_POSITIVE): The sh -c string built from request.form at BenchmarkTest00165.py:31,55-57 is registered unguarded via app.py:29-32, so it is OS command injection (CWE-78), not just the stock B603 note. Default app.run() loopback bind (app.py:52) keeps it HIGH; Flask 3.1 source unread, judged from knowledge.
     - A verifier's reasoning (DEFENSES, TRUE_POSITIVE): Unauthenticated POST input (testcode/BenchmarkTest00165.py:31) reaches an unescaped sh -c string at line 55, run at line 57; no guard in app.py. The benchmark purpose excuses nothing.

## Not validated (9)

The verifiers can reject a real finding. This is more likely when the finding's text is short, so read the reasons below. If a reason says that the code was not found, start a new triage in the folder that the list's paths start from.

- **F4** `B317` at `testcode/BenchmarkTest00292.py:51`: `Using xml.sax.make_parser to parse untrusted XML data is known to be vulnerable to XML attacks. Replace xml.sax.make_parser with its defusedxml equivalent function or make sure defusedxml.defuse_stdlib() is called` (SARIF level `warning`, from `Bandit`)
     - 1 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Stdlib unread; CPython's make_parser() resolves no external entities (00679.py:50 must enable it), so 00292.py:51-54 gives no file read or SSRF. Route is reachable and code ships (00292.py:28, app.py:31).
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Untrusted form data reaches the default parser at testcode/BenchmarkTest00292.py:54; external entities stay off (sibling 00679.py:50 enables them explicitly), so no XXE gain. Python/libexpat source unread; blowup judged from known defaults.
     - A verifier's reasoning (DEFENSES, TRUE_POSITIVE): XXE is closed: external entities are off by default and never enabled (testcode/BenchmarkTest00292.py:51). Unauthenticated entity-expansion DoS remains, bounded by expat (library not read), through the parse at testcode/BenchmarkTest00292.py:54.
- **F10** `B506` at `testcode/BenchmarkTest00658.py:53`: `Use of unsafe yaml load. Allows instantiation of arbitrary objects. Consider yaml.safe_load().` (SARIF level `warning`, from `Bandit`)
     - 1 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Line 48 overwrites bar with the constant 'a-Value' (set at line 43), so the header-derived param never reaches yaml.load at line 53 in testcode/BenchmarkTest00658.py. I read the whole path through the file; PyYAML was not read, and it is not needed here.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Line 48 overwrites bar with constant 'a-Value' (set at line 43) before yaml.load (line 53), so header input (line 44) never reaches it. Route is live via app.py:27-32, yet no attacker gain.
     - A verifier's reasoning (DEFENSES, TRUE_POSITIVE): POST route BenchmarkTest00658.py:27-28 feeds header names (:34-47) to yaml.Loader at :53, unguarded. PyYAML 6.0.2 decodes %-escapes in verbatim tags, so one header can call os.abort (library not read).
- **F1** `B317` at `testcode/BenchmarkTest00204.py:49`: `Using xml.sax.make_parser to parse untrusted XML data is known to be vulnerable to XML attacks. Replace xml.sax.make_parser with its defusedxml equivalent function or make sure defusedxml.defuse_stdlib() is called` (SARIF level `warning`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Form input reaches the default SAX parser at testcode/BenchmarkTest00204.py:31-52; external entities stay off, unlike testcode/BenchmarkTest00679.py:50. Stdlib and expat defaults judged from memory, unread; no gain.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Default CPython fetches no external entities (testcode/BenchmarkTest00204.py:49-50 sets no feature; 00679.py:50 sets one), so only expat-capped expansion remains: no gain. Stdlib source not read; judged from knowledge.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): Default make_parser (testcode/BenchmarkTest00204.py:49) leaves external entities off, unlike testcode/BenchmarkTest00679.py:50, so no XXE. Python and expat sources are outside the repo and were not read; judged from known defaults.
- **F2** `B317` at `testcode/BenchmarkTest00679.py:48`: `Using xml.sax.make_parser to parse untrusted XML data is known to be vulnerable to XML attacks. Replace xml.sax.make_parser with its defusedxml equivalent function or make sure defusedxml.defuse_stdlib() is called` (SARIF level `warning`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): testcode/BenchmarkTest00679.py:41-42 leave bar as constant 'moresafe', so request input (line 31) never reaches parseString (line 52). No attacker XML reaches the parser despite the line 50 entity flag.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Line 42 makes bar the constant 'moresafe' after lst.pop(0), so request input (line 31) never reaches parseString (line 52). The claimed untrusted-XML XXE impact is absent.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): Line 41 pops the attacker's param out of lst, so line 42 sets bar to constant 'moresafe' and parseString (line 52) gets no attacker XML. Nothing else feeds that parser.
- **F3** `B506` at `testcode/BenchmarkTest01099.py:47`: `Use of unsafe yaml load. Allows instantiation of arbitrary objects. Consider yaml.safe_load().` (SARIF level `warning`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): bar is the constant 'SomeOKString' (testcode/BenchmarkTest01099.py:41-42); request.path input (:31) never reaches yaml.load (:47). The unsafe yaml.Loader call is present, yet no attacker data reaches it, so reachable and gain are NO.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): testcode/BenchmarkTest01099.py:38-42 builds bar as the constant 'SomeOKString', so the yaml.load at :47 never sees request data; request.path (:31-40) is dead. Reachable and gain are NO.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): testcode/BenchmarkTest01099.py:42 gives bar only the constant 'SomeOKString' (lines 38-41), so request input never reaches yaml.load at line 47. Route is live (app.py:27-32), but no attacker data reaches the sink.
- **F6** `B102` at `testcode/BenchmarkTest00424.py:47`: `Use of exec detected.` (SARIF level `warning`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Form input only sets param (testcode/BenchmarkTest00424.py:32-35), and pop(0) at line 43 leaves bar a constant, so exec(bar) at line 47 gets no attacker data. app.py:27-32 loads the file, so it ships.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Line 44 sets bar to constant 'moresafe' after pop(0) at line 43, so exec at line 47 never runs input. Form keys reach only discarded list slot 0, so the route anonymous POST (line 28) gains nothing.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): Line 44 sets bar to lst\[1], always the constant 'moresafe' after pop(0) at line 43, so attacker input never reaches exec at testcode/BenchmarkTest00424.py:47. Only constants reach exec, so no injection.
- **F9** `B311` at `testcode/BenchmarkTest00627.py:57`: `Standard pseudo-random generators are not suitable for security/cryptographic purposes.` (SARIF level `note`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Any POST reaches the call (BenchmarkTest00627.py:27-28, 57; app.py:31-32 loads it), but the value guards nothing: lines 59-68 only pick greeting text for a constant name, and line 67 echoes it.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): The flagged random.random() value at testcode/BenchmarkTest00627.py:57 is a "remember me" cookie that is returned in the response body to any unauthenticated requester (:67) and gates only a constant greeting (:59-61). Predicting it grants no data, rights, or effect on others, and I found no other code that reads mysession\['rememberMe00627'] for authorization.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): The random.random() token at testcode/BenchmarkTest00627.py:57 is echoed to any requester whose cookie does not match (lines 59-67), so predicting it gains nothing. Present, ships and reachable hold (app.py:29-32, route at line 23); gain fails.
- **F11** `B311` at `testcode/BenchmarkTest00223.py:51`: `Standard pseudo-random generators are not suitable for security/cryptographic purposes.` (SARIF level `note`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): Line 61 returns the token to any cookieless requester, so predicting line 51's random value gains nothing; a CSPRNG leaves that disclosure intact. The route is anonymous (lines 27-28).
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): The token gates only a fixed "Welcome back: Isaac00223" greeting (testcode/BenchmarkTest00223.py:49,53-55), and no set_cookie exists in the repo, so predicting it gains nothing. The weak random.randint at line 51 is present and reachable by any requester.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): In testcode/BenchmarkTest00223.py, lines 57-61 hand the cookie value to any anonymous POST, so predicting it gains nothing; line 55 only greets a hard-coded user. Stdlib random source not read.
- **F12** `B324` at `testcode/BenchmarkTest00647.py:61`: `Use of weak MD5 hash for security. Consider usedforsecurity=False` (SARIF level `error`, from `Bandit`)
     - 0 of 3 verifiers found a complete attack path.
     - A verifier's reasoning (REACHABILITY, FALSE_POSITIVE): testcode/BenchmarkTest00647.py:61 MD5-hashes the attacker's own header name (34-44), saved to testfiles/passwordFile.txt (line 65), which no route serves (app.py:36-41). No secret or auth decision uses it: no gain.
     - A verifier's reasoning (IMPACT, FALSE_POSITIVE): Hash input is the requester's own header name (testcode/BenchmarkTest00647.py:40,44), appended to a file no route serves (line 65; app.py:41). No secret is exposed, so no gain.
     - A verifier's reasoning (DEFENSES, FALSE_POSITIVE): Digest goes only to testfiles/passwordFile.txt (testcode/BenchmarkTest00647.py:65-66), which no code reads or serves (app.py:36-41). The hashed value is an attacker-chosen header name, so MD5 gives no gain.

## About this report

Three verifiers check each finding for a complete attack path. Each looks hardest at one question: can an attacker reach the code (REACHABILITY), does it matter (IMPACT), does something already stop it (DEFENSES)? Before its verdict each verifier also answers four questions: is the flaw there, does the code ship, can an untrusted party reach it, and does that party gain anything. A verifier that finds a path but answers NO to any of them counts as finding none. A finding is valid if at least two find such a path and the third also answers. It is not validated if at least two find none. Otherwise it is not checked. The severity after a valid finding's id comes from the verifiers that confirmed it. One more agent, the prioritize step, puts the valid findings in the order to fix them.
