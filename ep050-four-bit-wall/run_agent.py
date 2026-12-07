"""EP050: run EP005's tiny harness v2 (same system prompt, same 5 tools, same tasks) against a local llama-server
(OpenAI-compatible API). Appends one JSON line per run to results.jsonl.
Usage: ../../.venv/bin/python run_agent.py <task> <rep> [--think medium|xhigh] [--cap-min 45]"""
import argparse, json, os, shutil, subprocess, sys, time
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
EP005 = os.path.join(HERE, "..", "..", "EP005-agent-harness", "lab")
sys.path.insert(0, EP005)
import tiny_harness as th  # SYSTEM, TOOLS_V2, run_tool: unchanged from EP005
from race import TASKS     # same task prompts as EP005

URL = "http://127.0.0.1:8090/v1/chat/completions"
OUT = os.path.join(HERE, "results.jsonl")
TOOLS = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                            "parameters": t["input_schema"]}} for t in th.TOOLS_V2]


def passed(d):
    return subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=d, capture_output=True).returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task"); ap.add_argument("rep", type=int)
    ap.add_argument("--think", default=None); ap.add_argument("--cap-min", type=float, default=45)
    ap.add_argument("--max-turns", type=int, default=30)
    a = ap.parse_args()
    d = os.path.join(HERE, "runs", f"{os.environ.get('TW_MODEL','m')}-{a.task}-{a.think or 'nothink'}-{a.rep}-{time.time_ns()}")
    shutil.copytree(os.path.join(EP005, "tasks", a.task), d, ignore=shutil.ignore_patterns("__pycache__"))
    kw = {"enable_thinking": False} if not a.think else {"enable_thinking": True, "reasoning_effort": a.think}
    messages = [{"role": "system", "content": th.SYSTEM}, {"role": "user", "content": TASKS[a.task]}]
    turns, log, stop = [], [], "max_turns"
    t0 = time.time()
    cwd = os.getcwd(); os.chdir(d)
    try:
        for turn in range(1, a.max_turns + 1):
            if time.time() - t0 > a.cap_min * 60:
                stop = "time_cap"; break
            body = {"messages": messages, "tools": TOOLS, "chat_template_kwargs": kw, "max_tokens": 4000,
                    "seed": a.rep * 1000 + turn}
            ts = time.time()
            r = requests.post(URL, json=body, timeout=3600).json()
            if "choices" not in r:
                stop = f"server_error: {json.dumps(r)[:300]}"; break
            m = r["choices"][0]["message"]; tm = r.get("timings", {})
            turns.append({"turn": turn, "secs": round(time.time() - ts, 1), "prompt_n": tm.get("prompt_n"),
                          "cache_n": tm.get("cache_n"), "predicted_n": tm.get("predicted_n"),
                          "pp_s": tm.get("prompt_per_second"), "tg_s": tm.get("predicted_per_second"),
                          "finish": r["choices"][0].get("finish_reason"),
                          "reasoning_chars": len(m.get("reasoning_content") or "")})
            msg = {"role": "assistant", "content": m.get("content") or ""}
            if m.get("reasoning_content"):
                msg["reasoning_content"] = m["reasoning_content"]
            calls = m.get("tool_calls") or []
            if calls:
                msg["tool_calls"] = calls
            messages.append(msg)
            if not calls:
                stop = "answered"; break
            for c in calls:
                name = c["function"]["name"]
                try:
                    args = json.loads(c["function"].get("arguments") or "{}")
                    out = th.run_tool(name, args)
                    if out is None:
                        out = f"error: unknown tool {name}"
                except Exception as e:
                    args, out = c["function"].get("arguments"), f"error: {e}"
                log.append({"turn": turn, "tool": name, "args": str(args)[:300], "out": str(out)[:200]})
                messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": str(out)})
    finally:
        os.chdir(cwd)
    wall = time.time() - t0
    ok = passed(d)
    row = {"model": os.environ.get("TW_MODEL","?"), "harness": "tiny2", "task": a.task, "rep": a.rep,
           "think": a.think or "off", "passed": ok, "stop": stop, "turns": len(turns), "wall_s": round(wall, 1),
           "prompt_tokens_new": sum(t["prompt_n"] or 0 for t in turns),
           "output_tokens": sum(t["predicted_n"] or 0 for t in turns),
           "tool_calls": len(log), "tool_errors": sum(1 for x in log if str(x["out"]).startswith("error")),
           "per_turn": turns, "tool_log": log, "dir": os.path.relpath(d, HERE), "ts": time.strftime("%FT%TZ", time.gmtime())}
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")
    json.dump(messages, open(os.path.join(d, "transcript.json"), "w"), indent=1)
    print(json.dumps({k: row[k] for k in ("task", "rep", "think", "passed", "stop", "turns", "wall_s",
                                           "prompt_tokens_new", "output_tokens", "tool_calls", "tool_errors")}))


if __name__ == "__main__":
    main()
