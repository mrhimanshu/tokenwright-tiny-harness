"""Ask Opus for small Python tasks: spec + correct impl + subtly wrong impl + tests. verify.py keeps only verified ones."""
import json, os, sys, re, anthropic
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
C = anthropic.Anthropic()
THEMES = ["text and string handling", "dates, times and money", "lists, ranges and pagination", "parsing small formats (CSV lines, query strings, versions)"]
P = """Write 9 small, realistic Python utility tasks about {theme}, the kind of helper a coding agent submits in a pull request.
For each task give:
- "name": function name
- "spec": a 2-4 sentence docstring-style spec that fully defines behaviour, INCLUDING the edge cases (empty input, boundaries, negatives, ties, rounding...)
- "good": a correct implementation (10-25 lines, plain stdlib, no comments that reveal intent)
- "bad": an implementation that looks just as clean and plausible but violates the spec on ONE edge case the spec explicitly mentions (off-by-one at a boundary, wrong tie rule, empty input, inclusive/exclusive, rounding direction, sign...). No comments hinting at the bug. Same style and length as "good".
- "tests": a list of 6-10 Python assert statements (strings) that the good version passes and the bad version fails at least one of.
Reply with ONLY a JSON list of 9 objects."""
out = open("tasks_raw.jsonl", "a")
for t in THEMES:
    r = C.messages.stream(model="claude-opus-5-6", max_tokens=16000, messages=[{"role": "user", "content": P.format(theme=t)}]).__enter__().get_final_message()
    txt = "".join(getattr(b, "text", "") for b in r.content); m = re.search(r"\[.*\]", txt, re.S)
    for o in json.loads(m.group(0)): o["theme"] = t; out.write(json.dumps(o) + "\n")
    print(t, r.usage.input_tokens, r.usage.output_tokens, flush=True)
