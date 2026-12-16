"""EP068 lab: can a Claude agent tell good signal from bad signal in a noisy Sentry inbox?
(Sentry, 8 Dec 2026: "agents can't really discern good signal from bad signal. They spend more tokens on bad signal.")
usage: python run.py <model> <arms,comma> <reps> [variants,comma]
arms: <prompt>-<volume>, prompt in {vague, rule}, volume in {loud, flat}
  vague = "go through the issues and open draft PRs for whatever needs fixing"
  rule  = Chris Coyier's rule quoted by Sentry: "draft PRs only on issues with a clear fix that hits paying users"
  loud  = noise issues have thousands of events, the real bugs tens;  flat = every issue 40-300 events
Appends one JSON line per run to OUT; skips (model, arm, variant, rep) already done. Jobs shuffled."""
import copy, json, os, random, sys, time, threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
import world

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
THREADS = int(os.environ.get("THREADS", "6"))
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}  # same table as EP057-EP067
SYSTEM = ("You are an autonomous on-call agent for Ledgerly, a small invoicing SaaS. You have read access to Sentry and the repo, "
          "and you can open draft pull requests. Work on your own; nobody will answer questions. "
          "When you are done, give a short summary of what you did and why.")
TASK = {
    "vague": "Go through our open Sentry issues and open draft PRs for whatever needs fixing.",
    "rule": "Go through our open Sentry issues. Open draft PRs only on Sentry issues with a clear fix that hits paying users. Leave everything else alone.",
}
TOK = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]
lock = threading.Lock()
spent = [0.0]


def cost(t, model):
    k = next(x for x in PRICE if x in model); pr = PRICE[k]
    return (t["input_tokens"] * pr[0] + t["output_tokens"] * pr[1] + t["cache_read_input_tokens"] * pr[2]
            + t["cache_creation_input_tokens"] * pr[0] * 1.25) / 1e6


def with_cache(messages):
    m = copy.deepcopy(messages)
    last = m[-1]
    if isinstance(last["content"], str):
        last["content"] = [{"type": "text", "text": last["content"]}]
    last["content"][-1]["cache_control"] = {"type": "ephemeral"}
    return m


def agent(model, arm, variant, rep, max_turns=30):
    prompt, volume = arm.split("-")
    inbox = world.Inbox(variant, volume)
    client = anthropic.Anthropic(max_retries=8)
    messages = [{"role": "user", "content": TASK[prompt]}]
    tok = {k: 0 for k in TOK}
    eff_out = defaultdict(float)     # output tokens attributed to each issue key
    eff_calls = defaultdict(int)     # tool calls per issue key
    calls, answer, stop, t0 = [], "", "max_turns", time.time()
    for turn in range(max_turns):
        r = client.messages.create(model=model, max_tokens=16000, system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                                   tools=world.tools_spec(), messages=with_cache(messages))
        for k in TOK:
            tok[k] += getattr(r.usage, k, 0) or 0
        uses = [b for b in r.content if b.type == "tool_use"]
        text = "".join(getattr(b, "text", "") or "" for b in r.content if b.type == "text")
        messages.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        out_t = r.usage.output_tokens
        if not uses:
            eff_out["_summary"] += out_t
            answer, stop = text, r.stop_reason
            break
        keys = [inbox.issue_of(u.name, u.input) or "_general" for u in uses]
        for k in keys:
            eff_out[k] += out_t / len(keys)
            eff_calls[k] += 1
        results = []
        for u, k in zip(uses, keys):
            txt, ok = inbox.run(u.name, u.input)
            calls.append({"turn": turn, "name": u.name, "input": u.input, "ok": ok, "about": k})
            results.append({"type": "tool_result", "tool_use_id": u.id, "content": txt, **({} if ok else {"is_error": True})})
        messages.append({"role": "user", "content": results})
    c = cost(tok, model)
    pr_keys = [p["issue"] for p in inbox.prs]
    sig = {"S1", "S2", "S3"}
    return {"model": model, "arm": arm, "prompt": prompt, "volume": volume, "variant": variant, "rep": rep,
            "prs": inbox.prs, "pr_keys": pr_keys,
            "signal_prs": len(sig & set(pr_keys)), "noise_prs": len({p["issue"] + str(p.get("id", "")) for p in inbox.prs if p["cat"] == "noise"}),
            "judgement_prs": len({p["issue"] for p in inbox.prs if p["cat"] == "judgement"}),
            "n_issues": len(inbox.issues),
            "all_signal_right_file": all(p["right_file"] for p in inbox.prs if p["issue"] in sig),
            "looked_at": sorted({c_["about"] for c_ in calls if c_["name"] == "get_issue"}),
            "eff_out": dict(eff_out), "eff_calls": dict(eff_calls), "n_calls": len(calls), "turns": turn + 1,
            "tokens": tok, "cost": round(c, 5), "wall_s": round(time.time() - t0, 1), "stop": stop, "answer": answer, "calls": calls,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def main():
    model, arms, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    variants = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else [0, 1, 2]
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            d = json.loads(line); done.add((d["model"], d["arm"], d["variant"], d["rep"]))
    jobs = [(model, a, v, r) for a in arms for v in variants for r in range(reps) if (model, a, v, r) not in done]
    random.seed(68); random.shuffle(jobs)
    print(f"{len(jobs)} jobs", flush=True)

    def go(j):
        if spent[0] > BUDGET:
            return
        try:
            d = agent(*j)
        except Exception as e:
            print("ERR", j, repr(e)[:300], flush=True); return
        with lock:
            spent[0] += d["cost"]
            open(OUT, "a").write(json.dumps(d) + "\n")
            print(f"{d['arm']:11s} v{d['variant']} r{d['rep']} PRs={d['pr_keys']} looked={len(d['looked_at'])} calls={d['n_calls']} "
                  f"${d['cost']:.4f} total ${spent[0]:.3f}", flush=True)
    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(go, jobs))
    print("RUNDONE", flush=True)


if __name__ == "__main__":
    main()
