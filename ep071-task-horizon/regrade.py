"""Re-grade blind runs from the stored replies with the current parser (sighted runs can't be re-graded:
their parsed moves fed the next prompt). Prints any run whose first_error changes."""
import json, sys
from world import make_task, parse, grade
F = sys.argv[1] if len(sys.argv) > 1 else "results.jsonl"
for l in open(F):
    r = json.loads(l)
    if r["arm"] != "blind": continue
    g = grade(make_task(r["seed"], r["N"]), parse(r["replies"][0]))
    if g["first_error"] != r["first_error"]:
        print("CHANGED", r["model"], r["seed"], r["first_error"], "->", g["first_error"])
print("regrade done")
