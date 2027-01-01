"""usage: python run.py <model> <arm> <rep> [effort]
arms: n3 (target + 2 random skills from other areas), sib5 (target + its 4 sibling skills), n60 (the 60 core skills),
      n200 (60 core + 140 other skills), n599 (the whole library).
Claude Code style: one Skill tool whose description lists the installed skills; the model must call Skill(name) when one fits.
Appends results.jsonl."""
import json, os, sys, time, random, concurrent.futures as cf
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
C = anthropic.Anthropic(max_retries=8)
HERE = os.path.dirname(os.path.abspath(__file__))
PRICE = {"claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20)}
L = json.load(open(os.path.join(HERE, "library.json"))); BY = {s["name"]: s for s in L}
T = json.load(open(os.path.join(HERE, "tasks.json"))); CORE = T["core"]; TASKS = T["tasks"]
AREAS = {}
for s in L: AREAS.setdefault(s["area"], []).append(s["name"])
STYLE = os.environ.get("STYLE", "detailed"); STYLE_KEY = "terse" if STYLE == "terse" else "request"
SYSTEM = ("You are an AI assistant working in the user's project. Installed skills are listed in the Skill tool. "
          "When the user's request matches one of the skills, invoke that skill with the Skill tool BEFORE doing anything else. "
          "If no skill fits, just answer the request directly.")

def tool(names):
    lst = "\n".join(f"- {n}: {BY[n]['description']}" for n in names)
    return dict(name="Skill", description="Execute a skill within the main conversation. Available skills:\n" + lst,
                input_schema=dict(type="object", properties=dict(skill=dict(type="string", description="The skill name, exactly as listed.")), required=["skill"]),
                cache_control={"type": "ephemeral"})

def library(arm, rep, task):
    rng = random.Random(f"{arm}|{rep}|{task['id'] if arm in ('n3', 'sib5') else ''}")
    tgt = task["target"]
    if arm == "n3":
        pool = [s["name"] for s in L if tgt is None or s["area"] != task["area"]]
        names = rng.sample(pool, 3) if tgt is None else [tgt] + rng.sample(pool, 2)
    elif arm == "sib5":
        names = list(AREAS[task["area"]]) if tgt else list(AREAS[rng.choice([a for a, v in AREAS.items() if len(v) == 5])])
    elif arm == "n60": names = list(CORE)
    elif arm == "n200":
        r2 = random.Random(f"n200pick|{rep}"); names = list(CORE) + r2.sample([s["name"] for s in L if s["name"] not in CORE], 140)
    elif arm == "n599": names = [s["name"] for s in L]
    rng.shuffle(names) if arm in ("n3", "sib5") else random.Random(f"order|{arm}|{rep}").shuffle(names)
    return names

def run1(model, arm, rep, task, effort):
    names = library(arm, rep, task)
    p = dict(model=model, max_tokens=3000, system=SYSTEM, tools=[tool(names)], messages=[{"role": "user", "content": task[STYLE_KEY]}],
             output_config={"effort": effort})
    t0 = time.time()
    for i in range(8):
        try: r = C.messages.create(**p); break
        except Exception as e: print("retry", repr(e)[:160], flush=True); time.sleep(10 * (i + 1))
    else: return None
    secs = time.time() - t0
    uses = [b for b in r.content if b.type == "tool_use"]
    picked = uses[0].input.get("skill") if uses else None
    u = r.usage; cr = getattr(u, "cache_read_input_tokens", 0) or 0; cw = getattr(u, "cache_creation_input_tokens", 0) or 0
    pi, po = PRICE[model]
    cost = (u.input_tokens * pi + cr * pi * 0.1 + cw * pi * 1.25 + u.output_tokens * po) / 1e6
    tgt = task["target"]
    if tgt is None: verdict = "false_trigger" if picked else "ok_none"
    elif picked == tgt: verdict = "correct"
    elif picked is None: verdict = "missed"
    elif picked in BY and BY[picked]["area"] == task["area"]: verdict = "sibling"
    elif picked in BY: verdict = "other_skill"
    else: verdict = "invented"
    return dict(style=STYLE, model=model, arm=arm, rep=rep, effort=effort, task=task["id"], kind=task["kind"], target=tgt, picked=picked, verdict=verdict,
                n_skills=len(names), pos=(names.index(tgt) if tgt in names else None), inp=u.input_tokens, cache_read=cr, cache_write=cw,
                out=u.output_tokens, cost=cost, secs=round(secs, 2), stop=r.stop_reason,
                text=("".join(getattr(b, "text", "") for b in r.content))[:300])

if __name__ == "__main__":
    model, arm, rep = sys.argv[1], sys.argv[2], int(sys.argv[3]); effort = sys.argv[4] if len(sys.argv) > 4 else "low"
    tasks = TASKS
    out = open(os.path.join(HERE, os.environ.get("OUT", "results.jsonl")), "a")
    res = []
    if arm in ("n60", "n200", "n599"):  # warm the cache with one call, then fan out
        d = run1(model, arm, rep, tasks[0], effort); res.append(d); out.write(json.dumps(d) + "\n"); out.flush(); tasks = tasks[1:]
    with cf.ThreadPoolExecutor(int(os.environ.get("PAR", "8"))) as ex:
        for d in ex.map(lambda t: run1(model, arm, rep, t, effort), tasks):
            if d: res.append(d); out.write(json.dumps(d) + "\n"); out.flush()
    import collections
    c = collections.Counter(d["verdict"] for d in res)
    print(model, arm, rep, dict(c), "cost", round(sum(d["cost"] for d in res), 3), "mean_in", round(sum(d["inp"] + d["cache_read"] + d["cache_write"] for d in res) / len(res)), flush=True)
