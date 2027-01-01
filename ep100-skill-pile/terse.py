"""Add a terse version of every skill request (how people really type: 3-9 words, no file names/numbers)."""
import json, os, re
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
C = anthropic.Anthropic(max_retries=8)
HERE = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(HERE, "tasks.json")))
sk = [t for t in T["tasks"] if t["kind"] == "skill"]
p = ("Rewrite each request below the way a busy person actually types to an assistant: 3-9 words, lowercase is fine, no file names, no numbers, "
     "no extra detail, but still clearly asking for the same job. Do not use the words of the skill name.\n\n" +
     "\n".join(f"{t['id']} (skill {t['target']}): {t['request']}" for t in sk) + '\nReply with a ```json block only: {"t01": "...", ...}')
r = C.messages.create(model="claude-sonnet-5-6", max_tokens=8000, messages=[{"role": "user", "content": p}], output_config={"effort": "low"})
t = "".join(getattr(b, "text", "") for b in r.content); d = json.loads(re.search(r"```(?:json)?\s*\n(.*?)```", t, re.S).group(1))
for x in sk: x["terse"] = d[x["id"]]
for x in T["tasks"]:
    if x["kind"] == "none": x["terse"] = x["request"]
json.dump(T, open(os.path.join(HERE, "tasks.json"), "w"), indent=1)
for x in sk[:60]: print(x["id"], x["target"], "|", x["terse"])
