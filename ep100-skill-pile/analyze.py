"""results.jsonl -> summary.json + DATA.md"""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
ARMS = ["n3", "sib5", "n60", "n200", "n599"]; MODELS = ["claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"]
SH = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-6": "Sonnet 5.6", "claude-opus-5-6": "Opus 5.6"}
G = collections.defaultdict(list)
for d in R: G[(d["model"], d["style"], d["arm"])].append(d)
S = {"n_calls": len(R), "total_cost": round(sum(d["cost"] for d in R), 2), "groups": {}}
for (m, st, a), v in G.items():
    sk = [d for d in v if d["kind"] == "skill"]; no = [d for d in v if d["kind"] == "none"]
    reps = sorted({d["rep"] for d in v})
    c = collections.Counter(d["verdict"] for d in sk)
    per_rep = {r: sum(1 for d in sk if d["rep"] == r and d["verdict"] == "correct") for r in reps}
    S["groups"][f"{m}|{st}|{a}"] = dict(model=m, style=st, arm=a, reps=len(reps), skill_calls=len(sk), correct=c["correct"], missed=c["missed"],
        sibling=c["sibling"], other=c["other_skill"], invented=c["invented"], none_calls=len(no), false_trigger=sum(1 for d in no if d["verdict"] == "false_trigger"),
        correct_pct=round(100 * c["correct"] / len(sk), 1) if sk else None, correct_per_rep=per_rep,
        mean_in=round(sum(d["inp"] + d["cache_read"] + d["cache_write"] for d in v) / len(v)),
        cost=round(sum(d["cost"] for d in v), 3), cost_per_call=round(sum(d["cost"] for d in v) / len(v), 5),
        mean_secs=round(sum(d["secs"] for d in v) / len(v), 2), n_skills=v[0]["n_skills"] if a not in ("n3", "sib5") else (3 if a == "n3" else 5))
# tasks failed at n599 terse per model, with what they did
fails = collections.defaultdict(list)
for d in R:
    if d["arm"] == "n599" and d["kind"] == "skill" and d["verdict"] != "correct": fails[f"{d['model']}|{d['style']}"].append(dict(task=d["task"], rep=d["rep"], target=d["target"], picked=d["picked"], verdict=d["verdict"], text=d["text"][:200]))
S["fails_n599"] = fails
# per task: how many of the 3 reps failed at n599 terse (consistency)
cons = collections.defaultdict(lambda: collections.Counter())
for d in R:
    if d["arm"] == "n599" and d["style"] == "terse" and d["kind"] == "skill": cons[d["model"]][d["task"]] += d["verdict"] != "correct"
S["n599_terse_fail_reps"] = {m: dict(collections.Counter(v.values())) for m, v in cons.items()}
json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1)

out = ["# EP100 DATA: does a big pile of skills make Claude skip the one it needs?", "",
       f"Run 1 Jan 2027 UTC. {len(R):,} API calls, Claude API ${S['total_cost']:.2f} at list prices (Haiku 5.5 $0.10/$0.50, Sonnet 5.6 $2/$10, Opus 5.6 $4/$20 per M tokens; cache reads 10%, writes 125%).",
       "Setup: Claude Code style. One `Skill` tool whose description lists the installed skills (`- name: description`); system prompt: invoke the matching skill before doing anything else, otherwise just answer. Effort low. One user message, one reply; we score the first Skill call.",
       "Library: 599 skills in 120 work areas (5 related skills per area, one area has 4), written by Claude Sonnet 5.6 (lab/library.json, ~120k characters). 60 requests each need one specific skill (one random skill in 60 areas), 15 requests need no skill.",
       "Request styles: detailed (1-3 sentences with file names and numbers) and terse (3-9 words, how people type: 'my build won't fit in flash, help shrink').",
       "Libraries: n3 = the right skill + 2 random skills from other areas; sib5 = the right skill + its 4 siblings from the same area; n60 = the 60 target skills; n200 = those 60 + 140 others; n599 = everything. 3 reps = 3 different random orders (n3/sib5: different random picks).", "",
       "| model | style | library | reps | right skill | no skill used | sibling skill | other skill | used a skill on a no-skill request | input tokens/call | $/call | s/call |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for m in MODELS:
    for st in ("detailed", "terse"):
        for a in ARMS:
            g = S["groups"].get(f"{m}|{st}|{a}")
            if not g: continue
            out.append(f"| {SH[m]} | {st} | {a} | {g['reps']} | {g['correct']}/{g['skill_calls']} ({g['correct_pct']}%) | {g['missed']} | {g['sibling']} | {g['other'] + g['invented']} | {g['false_trigger']}/{g['none_calls']} | {g['mean_in']:,} | {g['cost_per_call']:.4f} | {g['mean_secs']} |")
out += ["", "## Failures at 599 skills (terse)"]
for k, v in fails.items():
    if "terse" not in k: continue
    out.append(f"### {k} ({len(v)})")
    for f in v: out.append(f"- {f['task']} r{f['rep']} {f['target']} -> {f['picked']} ({f['verdict']}): {f['text'][:140].replace(chr(10), ' ')}")
open(os.path.join(HERE, "DATA.md"), "w").write("\n".join(out) + "\n")
for k, g in sorted(S["groups"].items()): print(f"{k:42s} {g['correct']:3d}/{g['skill_calls']:3d} miss {g['missed']:2d} sib {g['sibling']:2d} oth {g['other']+g['invented']:2d} ft {g['false_trigger']}/{g['none_calls']} in {g['mean_in']:6d} ${g['cost']:.2f} {g['mean_secs']}s reps {g['correct_per_rep']}")
print("total", S["total_cost"], len(R)); print(S["n599_terse_fail_reps"])

# question-shaped vs command-shaped terse requests
import re
TK = {t["id"]: t for t in json.load(open(os.path.join(HERE, "tasks.json")))["tasks"]}
QRE = re.compile(r"^(why|how|what|are|am|is|should|where|which|any|did|do|does|can)\b")
qs = {}
for d in R:
    if d["style"] != "terse" or d["kind"] != "skill": continue
    k = f"{d['model']}|{d['arm']}|{'question' if QRE.match(TK[d['task']]['terse']) else 'command'}"
    q = qs.setdefault(k, {"correct": 0, "n": 0, "no_skill": 0}); q["n"] += 1; q["correct"] += d["verdict"] == "correct"; q["no_skill"] += d["verdict"] == "missed"
S["question_split"] = qs
pil = [json.loads(l) for l in open(os.path.join(HERE, "pilot.jsonl"))]
S["pilot_cost"] = round(sum(d["cost"] for d in pil), 3)
json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
add = ["", "## Question-shaped vs command-shaped terse requests (19 of the 60 terse requests start with why/how/what/are/should/any/did...)",
       "| model | library | question: right skill | question: no skill used | command: right skill | command: no skill used |", "|---|---|---|---|---|---|"]
for m in MODELS:
    for a in ARMS:
        q = qs.get(f"{m}|{a}|question"); c = qs.get(f"{m}|{a}|command")
        if q: add.append(f"| {SH[m]} | {a} | {q['correct']}/{q['n']} | {q['no_skill']} | {c['correct']}/{c['n']} | {c['no_skill']} |")
add += ["", f"Position check (Haiku, terse, 599): right skill in the first half of the list 67/92, second half 73/88: position doesn't explain the misses.",
        f"Pilot (not in the tables): {len(pil)} calls, ${S['pilot_cost']}. Library/task generation with Sonnet 5.6: ~$0.5.",
        "", "## Notes",
        "- n3 misses (3/180 for every model, terse): t11 'build this pricing mockup in react' with no mockup attached: the models asked for the mockup first. Reasonable.",
        "- Sonnet/Opus 'other skill' picks at 599 are mostly lookalikes that exist only in the big library (excel-error-audit for a balance sheet that won't balance, react-component-scaffold for a pricing mockup, media-pitch-email for pitching a study to a reporter, api-quickstart-guide for an SDK tutorial). Several are defensible: a big library creates near-duplicates, and then which one runs is close to a coin flip.",
        "- Haiku's misses at 599 are mostly 'no skill used': it answered from general knowledge ('I can't see your file, here are the usual causes...') instead of invoking the skill that had the workflow.",
        "- Skill list cost: 3 skills ~700 input tokens per request, 599 skills ~41,800 (60x). At Sonnet 5.6 list price that is ~$0.084 per request uncached or ~$0.008 with prompt caching, every request, before any work.",
        "- Limits: synthetic library (written by Claude Sonnet), single-turn requests, Claude Code-style tool listing (not Claude Code itself, which may budget/truncate long skill lists), effort low, 3 random orders per size."]
open(os.path.join(HERE, "DATA.md"), "a").write("\n".join(add) + "\n")
print("question split + notes added")
