"""EP067 lab: do parallel tool calls make a Claude agent faster? (DeepSeek V4.1-Flash-1214 claim, tested on Claude)
usage: python run.py <model> <arms,comma> <reps> [tasks,comma]
arms: default  = parallel allowed (API default), calls in one turn run at the same time
      serial   = tool_choice auto + disable_parallel_tool_use (one call per turn)
      prompted = default + Anthropic's recommended <use_parallel_tool_calls> system prompt
      loop     = default API, but the harness executes the calls of a turn one after another (for loop)
      split    = default, but the harness returns each tool_result in its own user message (the docs' "wrong" format)
Appends one JSON line per run to results.jsonl; skips (model, arm, task, rep) already done. Jobs shuffled (arms interleaved)."""
import json, os, random, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
import world

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
THREADS = int(os.environ.get("THREADS", "6"))
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}  # same table as EP057-EP066
BASE = "You are an operations assistant for a small online shop. Use the tools to look things up; never guess a value you can look up. When you have everything, give a short final answer with the numbers."
PAR = ("<use_parallel_tool_calls>\nFor maximum efficiency, whenever you perform multiple independent operations, invoke all relevant tools "
       "simultaneously rather than sequentially. Prioritize calling tools in parallel whenever possible. For example, when reading 3 files, "
       "run 3 tool calls in parallel to read all 3 files into context at the same time. When running multiple read-only commands like `ls` "
       "or `list_dir`, always run all of the commands in parallel. Err on the side of maximizing parallel tool calls rather than running too "
       "many tools sequentially.\n</use_parallel_tool_calls>")
TOK = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]
lock = threading.Lock()
spent = [0.0]


def cost(t, model):
    k = next(x for x in PRICE if x in model); pr = PRICE[k]
    return (t["input_tokens"] * pr[0] + t["output_tokens"] * pr[1] + t["cache_read_input_tokens"] * pr[2]
            + t["cache_creation_input_tokens"] * pr[0] * 1.25) / 1e6


def agent(model, arm, task, rep, max_turns=25):
    kind, prompt, check, ideal_rounds, min_calls = world.TASKS[task]
    client = anthropic.Anthropic(max_retries=8)
    system = BASE + ("\n\n" + PAR if arm == "prompted" else "")
    tool_choice = {"type": "auto", "disable_parallel_tool_use": True} if arm == "serial" else {"type": "auto"}
    messages = [{"role": "user", "content": prompt}]
    tok = {k: 0 for k in TOK}
    rounds, batches, calls, bad, model_s, tool_s, serial_tool_s = 0, [], [], 0, 0.0, 0.0, 0.0
    answer, stop, t0 = "", "max_turns", time.time()
    for turn in range(max_turns):
        tm = time.time()
        r = client.messages.create(model=model, max_tokens=8000, system=system, tools=world.TOOLS,
                                   tool_choice=tool_choice, messages=messages)
        model_s += time.time() - tm
        for k in TOK:
            tok[k] += getattr(r.usage, k, 0) or 0
        uses = [b for b in r.content if b.type == "tool_use"]
        text = "".join(getattr(b, "text", "") or "" for b in r.content if b.type == "text")
        messages.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        if not uses:
            answer, stop = text, r.stop_reason
            break
        rounds += 1
        batches.append(len(uses))
        tt = time.time()
        if arm == "loop":   # harness runs the batch one call after another (a plain for loop)
            outs = [world.run_tool(u.name, u.input) for u in uses]
        else:
            with ThreadPoolExecutor(max_workers=len(uses)) as ex:
                outs = list(ex.map(lambda u: world.run_tool(u.name, u.input), uses))
        tool_s += time.time() - tt
        serial_tool_s += len(uses) * world.LAT
        results = []
        for u, (txt, ok) in zip(uses, outs):
            calls.append({"turn": turn, "name": u.name, "input": u.input, "ok": ok})
            bad += (not ok)
            results.append({"type": "tool_result", "tool_use_id": u.id, "content": txt, **({} if ok else {"is_error": True})})
        if arm == "split":
            for res in results:
                messages.append({"role": "user", "content": [res]})
        else:
            messages.append({"role": "user", "content": results})
    wall = time.time() - t0
    c = cost(tok, model)
    return {"model": model, "arm": arm, "task": task, "kind": kind, "rep": rep, "correct": bool(check(answer)),
            "wall_s": round(wall, 2), "model_s": round(model_s, 2), "tool_s": round(tool_s, 2), "serial_tool_s": round(serial_tool_s, 2),
            "rounds": rounds, "ideal_rounds": ideal_rounds, "n_calls": len(calls), "min_calls": min_calls, "bad_calls": bad,
            "batches": batches, "max_batch": max(batches or [0]), "multi_call_turns": sum(1 for b in batches if b > 1),
            "tokens": tok, "cost": round(c, 5), "stop": stop, "answer": answer, "calls": calls, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def main():
    model, arms, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    tasks = sys.argv[4].split(",") if len(sys.argv) > 4 else list(world.TASKS)
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            d = json.loads(line); done.add((d["model"], d["arm"], d["task"], d["rep"]))
    jobs = [(model, a, t, r) for a in arms for t in tasks for r in range(reps) if (model, a, t, r) not in done]
    random.seed(67); random.shuffle(jobs)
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
            print(f"{d['arm']:8s} {d['task']:13s} r{d['rep']} ok={d['correct']!s:5s} wall={d['wall_s']:6.1f} rounds={d['rounds']:2d} "
                  f"calls={d['n_calls']:2d} batches={d['batches']} bad={d['bad_calls']} ${d['cost']:.4f} total ${spent[0]:.3f}", flush=True)
    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(go, jobs))
    print("RUNDONE", flush=True)


if __name__ == "__main__":
    main()
