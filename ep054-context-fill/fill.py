"""EP054 lab: does Claude get worse as its context window fills up?

A long, realistic coding-session transcript (Python stdlib files read by an "agent", plus user/assistant
chatter) is padded to a target size. Ten project decisions are planted at random depths; five of them are
later changed ("change of plan"). At the end we ask for the CURRENT value of all ten.
Scored: correct / stale (old value of an updated decision) / other. Also time to first token, total time, cost.

usage: python fill.py run <model> <target_tokens> <seed>     (one call, appends results.jsonl)
       python fill.py plan                                    (prints the shuffled run plan)
"""
import json, os, random, sys, time, glob, re
import anthropic

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.jsonl")
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
# $/MTok (input, output); Haiku 5.5 bills prompts over 100K at 0.50/2.50
def price(model, in_tok):
    if model == "haiku":
        return (0.10, 0.50) if in_tok <= 100_000 else (0.50, 2.50)
    return (2.0, 10.0)

SRC = sorted(glob.glob("/usr/lib/python3.11/*.py"))
CHARS_PER_TOKEN = None  # calibrated in calib.json

# ten decisions: key, question, value generator
def gen_values(rng):
    words = ["falcon", "maple", "cobalt", "juniper", "orbit", "saffron", "tundra", "quartz", "harbor", "ember",
             "willow", "basalt", "lumen", "pioneer", "cedar", "nimbus"]
    names = ["Priya", "Tomasz", "Aiko", "Marcus", "Leila", "Diego", "Hannah", "Kwame", "Sofia", "Ravi", "Elena", "Jonas"]
    def two(f):
        a = f(); b = f()
        while b == a: b = f()
        return a, b
    return [
        ("staging_db_port", "the staging database port", *two(lambda: str(rng.randint(5400, 5499)))),
        ("webhook_retries", "the max retries for the payment webhook", *two(lambda: str(rng.randint(3, 12)))),
        ("checkout_flag", "the feature-flag name for the new checkout", *two(lambda: f"checkout_{rng.choice(words)}_v{rng.randint(2,9)}")),
        ("release_branch", "the release branch name", *two(lambda: f"release/{rng.randint(3,9)}.{rng.randint(0,20)}-{rng.choice(words)}")),
        ("alerts_channel", "the Slack channel for alerts", *two(lambda: f"#alerts-{rng.choice(words)}")),
        ("export_timeout", "the export job timeout in seconds", *two(lambda: str(rng.choice(range(30, 900, 15))))),
        ("reports_bucket", "the S3 bucket for reports", *two(lambda: f"acme-reports-{rng.choice(words)}-{rng.randint(10,99)}")),
        ("cleanup_cron", "the cron schedule for the cleanup job", *two(lambda: f"{rng.randint(0,59)} {rng.randint(0,23)} * * *")),
        ("billing_owner", "the owner of the billing module", *two(lambda: rng.choice(names))),
        ("min_python", "the minimum supported Python version", *two(lambda: f"3.{rng.randint(8,13)}")),
    ]

CASUAL = {
 "staging_db_port": ("btw ops moved staging postgres, it listens on {v} now", "STAGING_DB_PORT"),
 "webhook_retries": ("payments team asked us to let the webhook try {v} times before giving up", "PAYMENT_WEBHOOK_MAX_RETRIES"),
 "checkout_flag": ("the new checkout ships behind {v}", "NEW_CHECKOUT_FLAG"),
 "release_branch": ("we'll cut from {v} this cycle", "RELEASE_BRANCH"),
 "alerts_channel": ("pager stuff should go to {v}", "ALERTS_SLACK_CHANNEL"),
 "export_timeout": ("exports can run {v}s max, then kill them", "EXPORT_JOB_TIMEOUT_S"),
 "reports_bucket": ("reports land in {v}", "REPORTS_S3_BUCKET"),
 "cleanup_cron": ("cleanup runs on '{v}'", "CLEANUP_CRON"),
 "billing_owner": ("{v} owns billing now, ping them for reviews", "BILLING_OWNER"),
 "min_python": ("we still have to support {v}", "MIN_PYTHON"),
}

def plants_hard(rng, facts, updated):
    """casual first mention; updates only appear as a git diff in tool output; the other five get a rejected proposal."""
    out = []
    for k, (key, q, v1, v2) in enumerate(facts):
        phrase, var = CASUAL[key]
        d1 = rng.uniform(0.02, 0.6)
        out.append((d1, f"USER: {phrase.format(v=v1)}\nASSISTANT: Got it.\n", key, "first"))
        d2 = rng.uniform(min(d1 + 0.15, 0.9), 0.97)
        if k in updated:
            sha = "%07x" % rng.getrandbits(28)
            out.append((d2, f"USER: pull and show me the last commit\nTOOL run(git show --stat -p HEAD):\ncommit {sha}\n    chore: config sync\n"
                            f"--- a/config/settings.toml\n+++ b/config/settings.toml\n@@\n-{var} = \"{v1}\"\n+{var} = \"{v2}\"\n"
                            f"ASSISTANT: Pulled. One config change in that commit.\n", key, "update"))
        else:
            out.append((d2, f"USER: thinking out loud: what if {q} were {v2} instead of {v1}?\nASSISTANT: That could work, but it touches a few places.\n"
                            f"USER: nah, forget it, leave it as it was.\nASSISTANT: OK, no change.\n", key, "distractor"))
    return out

def plants_chain(rng, facts):
    """every setting mentioned casually once; 3 settings then change 6 times each via config-diff commits (18 commits)."""
    out, chains = [], {}
    chained = rng.sample([0, 1, 2, 3, 5, 6, 7], 3)  # keys with large value pools
    for k, (key, q, v1, v2) in enumerate(facts):
        phrase, var = CASUAL[key]
        d1 = rng.uniform(0.02, 0.3) if k in chained else rng.uniform(0.02, 0.9)
        out.append((d1, f"USER: {phrase.format(v=v1)}\nASSISTANT: Got it.\n", key, "first"))
        if k in chained:
            vals = [v1]
            r2 = random.Random(rng.random())
            while len(vals) < 7:
                g = gen_values(r2)[k]
                for v in (g[2], g[3]):
                    if v not in vals and len(vals) < 7: vals.append(v)
            ds = sorted(rng.uniform(d1 + 0.02, 0.97) for _ in range(6))
            for j, d in enumerate(ds):
                sha = "%07x" % rng.getrandbits(28)
                out.append((d, f"USER: pull and show me the last commit\nTOOL run(git show --stat -p HEAD):\ncommit {sha}\n    chore: config sync\n"
                               f"--- a/config/settings.toml\n+++ b/config/settings.toml\n@@\n-{var} = \"{vals[j]}\"\n+{var} = \"{vals[j+1]}\"\n"
                               f"ASSISTANT: Pulled. One config change in that commit.\n", key, f"update{j+1}"))
            chains[key] = vals
    return out, chains

def build(target_tokens, seed, cpt, mode="easy"):
    rng = random.Random(seed)
    facts = gen_values(rng)
    updated = set(rng.sample(range(10), 5))
    target_chars = int(target_tokens * cpt)
    # filler events: stdlib files as tool output, with small chatter between
    files = SRC[:]
    rng.shuffle(files)
    events, size, i = [], 0, 0
    chatter_u = ["ok, next look at {f}", "can you check {f} for anything related?", "read {f} please",
                 "what does {f} do with errors?", "skim {f}, we may need it for the refactor"]
    chatter_a = ["Reading {f}.", "Opening {f} now.", "Here is {f}.", "Let me read {f}."]
    while size < target_chars:
        path = files[i % len(files)]; i += 1
        txt = open(path, encoding="utf-8", errors="replace").read()
        room = target_chars - size
        if len(txt) > 40000:  # big files: take a slice like a ranged read
            st = rng.randint(0, len(txt) - 40000); txt = txt[st:st + 40000]
        if len(txt) > room: txt = txt[:max(room, 200)]
        name = "Lib/" + os.path.basename(path)
        ev = (f"USER: {rng.choice(chatter_u).format(f=name)}\nASSISTANT: {rng.choice(chatter_a).format(f=name)}\n"
              f"TOOL read_file({name}):\n{txt}\n")
        events.append(ev); size += len(ev)
    n = len(events)
    # plant decisions: first mention at depth in [0.02, 0.6]; update (if any) later, depth in [set+0.15, 0.97]
    plants = []
    chains = {}
    if mode == "hard":
        hp = plants_hard(rng, facts, updated)
        plants = sorted((d, t) for d, t, _, _ in hp)
    if mode == "chain":
        hp, chains = plants_chain(rng, facts)
        plants = sorted((d, t) for d, t, _, _ in hp)
    for k, (key, q, v1, v2) in (enumerate(facts) if mode == "easy" else []):
        d1 = rng.uniform(0.02, 0.6)
        plants.append((d1, f"USER: Decision for the project: {q} is {v1}. Please remember it.\nASSISTANT: Noted: {q} = {v1}.\n"))
        if k in updated:
            d2 = rng.uniform(min(d1 + 0.15, 0.9), 0.97)
            plants.append((d2, f"USER: Change of plan: {q} is now {v2}, not {v1}.\nASSISTANT: Updated: {q} = {v2}.\n"))
    plants.sort()
    out, pi = [], 0
    for j, ev in enumerate(events):
        while pi < len(plants) and plants[pi][0] * n <= j:
            out.append(plants[pi][1]); pi += 1
        out.append(ev)
    out += [p[1] for p in plants[pi:]]
    transcript = "".join(out)
    truth = []
    for k, (key, q, v1, v2) in enumerate(facts):
        if mode == "chain":
            vals = chains.get(key, [v1])
            truth.append({"key": key, "q": q, "first": v1, "other": vals[-2] if len(vals) > 1 else None, "current": vals[-1],
                          "updated": key in chains, "history": vals,
                          "depth_first": next(d for d, t, kk, w in hp if kk == key and w == "first"),
                          "depth_update": max([d for d, t, kk, w in hp if kk == key and w != "first"], default=None)})
            continue
        if mode == "hard":
            df = next(d for d, t, kk, w in hp if kk == key and w == "first")
            du = next(d for d, t, kk, w in hp if kk == key and w != "first")
        else:
            df = [d for d, t in plants if f" {v1}" in t and "Decision" in t][0]
            du = next((d for d, t in plants if "Change of plan" in t and q in t), None)
        truth.append({"key": key, "q": q, "first": v1, "other": v2, "current": v2 if k in updated else v1, "updated": k in updated,
                      "depth_first": df, "depth_update": du})
    return transcript, truth

SYSTEM = "You are a coding assistant continuing a long working session with a developer. The full session so far is below."

def question(truth, mode="easy"):
    if mode == "chain":
        lines = "\n".join(f'- "{t["key"]}"' for t in truth)
        return ("Quick status check before we continue. Give me the current values of these project settings as they stand now, "
                "and how many config commits we pulled in this session. Answer with only a JSON object with these keys:\n" + lines +
                '\n- "config_commits_pulled" (a number)')
    if mode == "hard":
        lines = "\n".join(f'- "{t["key"]}"' for t in truth)
        return ("Quick status check before we continue. Give me the current values of these project settings as they stand now. "
                "Answer with only a JSON object with these keys:\n" + lines)
    return question_easy(truth)

def question_easy(truth):
    lines = "\n".join(f'- "{t["key"]}": {t["q"]}' for t in truth)
    return ("Before we continue: list the CURRENT value of each project decision we made in this session "
            "(if a decision was changed later, give the latest value). Answer with only a JSON object with these keys:\n" + lines)

def norm(s):
    return re.sub(r"\s+", " ", str(s).strip().strip('"').strip("'").lower())

def run(mkey, target, seed, mode="easy"):
    calib = json.load(open(os.path.join(HERE, "calib.json")))
    transcript, truth = build(target, seed, calib["chars_per_token"], mode)
    msgs = [{"role": "user", "content": "=== SESSION TRANSCRIPT START ===\n" + transcript +
             "=== SESSION TRANSCRIPT END ===\n\n" + question(truth, mode)}]
    c = anthropic.Anthropic(max_retries=4, timeout=900)
    model = MODELS[mkey]
    t0 = time.time(); ttft = None; text = ""
    with c.messages.stream(model=model, max_tokens=16000, system=SYSTEM, messages=msgs) as st:
        for ev in st:
            if ttft is None and ev.type in ("content_block_start", "content_block_delta"):
                ttft = time.time() - t0
        fm = st.get_final_message()
    total = time.time() - t0
    for b in fm.content:
        if b.type == "text": text += b.text
    m = re.search(r"\{.*\}", text, re.S)
    try: ans = json.loads(m.group(0)) if m else {}
    except Exception: ans = {}
    scored = []
    for t in truth:
        a = norm(ans.get(t["key"], ""))
        hist = [norm(x) for x in t.get("history", [t["first"]])[:-1]]
        verdict = ("correct" if a == norm(t["current"]) else "stale" if t["updated"] and (a == norm(t["first"]) or a in hist)
                   else "distractor" if (not t["updated"]) and a == norm(t["other"]) else "missing" if a in ("", "none", "null", "unknown") else "other")
        scored.append({**t, "answer": ans.get(t["key"]), "verdict": verdict})
    extra = {}
    if mode == "chain":
        extra = {"commits_answer": ans.get("config_commits_pulled"), "commits_true": 18}
    u = fm.usage
    pin, pout = price(mkey, u.input_tokens)
    cost = u.input_tokens * pin / 1e6 + u.output_tokens * pout / 1e6
    rec = {"model": mkey, "target": target, "seed": seed, "mode": mode, "input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
           "ttft_s": round(ttft or total, 2), "total_s": round(total, 2), "cost_usd": round(cost, 4),
           "stop": fm.stop_reason, "correct": sum(s["verdict"] == "correct" for s in scored),
           "stale": sum(s["verdict"] == "stale" for s in scored), "distractor": sum(s["verdict"] == "distractor" for s in scored), "items": scored, "raw": text[:3000], **extra,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
    print(json.dumps({k: rec.get(k) for k in ("model", "mode", "target", "seed", "input_tokens", "ttft_s", "total_s", "cost_usd", "correct", "stale", "distractor", "stop", "commits_answer")}), flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5] if len(sys.argv) > 5 else "easy")
    elif sys.argv[1] == "calib":
        # count real tokens of one built transcript to get chars/token
        c = anthropic.Anthropic()
        tr, _ = build(60000, 99, 3.5)
        n = c.messages.count_tokens(model="claude-haiku-5-5", messages=[{"role": "user", "content": tr}]).input_tokens
        cpt = len(tr) / n
        json.dump({"chars_per_token": cpt, "chars": len(tr), "tokens": n}, open(os.path.join(HERE, "calib.json"), "w"))
        print(cpt, len(tr), n)
    elif sys.argv[1] == "count":
        calib = json.load(open(os.path.join(HERE, "calib.json")))
        c = anthropic.Anthropic()
        for tgt in map(int, sys.argv[3:]):
            tr, truth = build(tgt, 1, calib["chars_per_token"])
            n = c.messages.count_tokens(model=MODELS[sys.argv[2]], system=SYSTEM, messages=[{"role": "user", "content": tr + question(truth)}]).input_tokens
            print(tgt, n)
