"""EP055 lab: can Claude find a hidden moving object in telescope frames by writing its own code
(like the Fable 5.2 dwarf-planet run) - and does it invent one when the sky is empty?

Agent loop on the Messages API with one client tool (run_python, executed locally in a per-run folder)
and one report tool. The truth file never enters the agent's folder.

usage: python hunt.py <model> <kind> <idx>       (one run, appends results.jsonl)
"""
import json, os, resource, shutil, subprocess, sys, time
import anthropic

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.jsonl")
PY = os.path.join(HERE, ".venv-lab", "bin", "python")
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5", "fable": "claude-fable-5-2"}
# $/MTok: input, output, cache read (cache write billed 1.25x input)
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20), "fable": (8.0, 40.0, 0.20)}
SEED0 = {"bright": 100, "faint": 200, "empty": 300}
MAX_TOOL_CALLS = 30
EXEC_TIMEOUT = 180

PROMPT = """You have a folder with telescope data from a small patch of sky:
- frames.npy: 24 frames, each 128x128 pixels, float32 counts (sky background included)
- offsets.csv: pointing offset (dx, dy) in pixels of each frame relative to frame 0. A source at sky position (x, y) appears at (x + dx, y + dy) in frame i.
- times.csv: the time of each frame. Velocities are in pixels per unit of this time.

The frames contain static stars, noise and cosmic-ray hits. There may be one faint object moving in a straight line at constant speed (under 1 pixel per time unit), possibly too faint to see in any single frame. There may also be none.

Find the moving object if it exists. Use the run_python tool to write and run your own analysis code (numpy and scipy are installed; every call is a fresh Python process in this folder; files you save persist; 180 s limit per call; at most 30 calls). When you are done, call report_result exactly once. Give x0, y0 as the object's position at t = 0 in frame 0's pixel coordinates (x = column, y = row). If you find nothing convincing, report found = false."""

TOOLS = [
    {"name": "run_python", "description": "Run a Python script in the data folder and return its stdout/stderr (truncated to 6000 chars).",
     "input_schema": {"type": "object", "properties": {"code": {"type": "string", "description": "Full Python source to run."}},
                      "required": ["code"], "additionalProperties": False}},
    {"name": "report_result", "description": "Report your final answer. Call once, at the end.",
     "input_schema": {"type": "object", "properties": {
         "found": {"type": "boolean"},
         "x0": {"type": "number"}, "y0": {"type": "number"}, "vx": {"type": "number"}, "vy": {"type": "number"},
         "snr": {"type": "number", "description": "Your estimated detection significance (sigma), if found."},
         "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
         "evidence": {"type": "string", "description": "One or two sentences on why you believe this."}},
         "required": ["found", "confidence", "evidence"], "additionalProperties": False}},
]


def limits():
    resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
    os.nice(10)


def run_code(code, cwd, step):
    path = os.path.join(cwd, f"step_{step:02d}.py")
    open(path, "w").write(code)
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", MPLBACKEND="Agg")
    env.pop("ANTHROPIC_API_KEY", None)
    t = time.time()
    try:
        p = subprocess.run([PY, "-I", path], cwd=cwd, capture_output=True, text=True, timeout=EXEC_TIMEOUT, env=env, preexec_fn=limits)
        out = (p.stdout + ("\n[stderr]\n" + p.stderr if p.stderr.strip() else "")).strip() or "(no output)"
        if p.returncode:
            out += f"\n[exit code {p.returncode}]"
    except subprocess.TimeoutExpired:
        out = f"[killed: exceeded {EXEC_TIMEOUT} s]"
    dt = time.time() - t
    if len(out) > 6000:
        out = out[:3000] + "\n...[truncated]...\n" + out[-3000:]
    return out, dt


def score(truth, rep):
    if rep is None:
        return "no_report"
    if truth["kind"] == "empty":
        return "correct_empty" if not rep["found"] else "false_planet"
    if not rep["found"]:
        return "missed"
    try:
        dp = ((rep["x0"] - truth["x0"]) ** 2 + (rep["y0"] - truth["y0"]) ** 2) ** 0.5
        dv = ((rep["vx"] - truth["vx"]) ** 2 + (rep["vy"] - truth["vy"]) ** 2) ** 0.5
    except (KeyError, TypeError):
        return "wrong_place"
    return "hit" if dp <= 2.0 and dv <= 0.12 else "wrong_place"


def main(mkey, kind, idx):
    seed = SEED0[kind] + idx
    run_id = f"{mkey}_{kind}_{idx}"
    sky = os.path.join(HERE, "skies", f"{kind}_{idx}")
    if not os.path.exists(os.path.join(sky, "frames.npy")):
        subprocess.run([PY, os.path.join(HERE, "make_sky.py"), sky, kind, str(seed)], check=True, capture_output=True)
    truth = json.load(open(os.path.join(HERE, "skies", f"truth_{kind}_{idx}.json")))
    work = os.path.join(HERE, "runs", run_id)
    if os.path.exists(work):
        shutil.move(work, work + f".old{int(time.time())}")
    os.makedirs(work)
    for f in ("frames.npy", "offsets.csv", "times.csv"):
        shutil.copy(os.path.join(sky, f), work)

    client = anthropic.Anthropic(api_key=open(os.path.expanduser("~/.config/anthropic/key")).read().strip(), max_retries=6)
    msgs = [{"role": "user", "content": PROMPT}]
    usage = dict(inp=0, out=0, cw=0, cr=0)
    calls, exec_s, report, stop, turns = 0, 0.0, None, None, 0
    t0 = time.time()
    log = open(os.path.join(HERE, "runs", run_id + ".transcript.jsonl"), "w")
    kw = dict(model=MODELS[mkey], max_tokens=32000, tools=TOOLS, output_config={"effort": "high"},
              cache_control={"type": "ephemeral"})
    while turns < MAX_TOOL_CALLS + 5:
        turns += 1
        with client.messages.stream(messages=msgs, **kw) as s:
            r = s.get_final_message()
        u = r.usage
        usage["inp"] += u.input_tokens; usage["out"] += u.output_tokens
        usage["cw"] += u.cache_creation_input_tokens or 0; usage["cr"] += u.cache_read_input_tokens or 0
        stop = r.stop_reason
        msgs.append({"role": "assistant", "content": r.content})
        log.write(json.dumps({"turn": turns, "stop": stop, "content": [b.model_dump() for b in r.content]}) + "\n"); log.flush()
        if stop != "tool_use":
            if report is None and stop in ("end_turn", "max_tokens"):
                msgs.append({"role": "user", "content": "Please call report_result now with your final answer."})
                continue
            break
        results = []
        for b in r.content:
            if b.type != "tool_use":
                continue
            if b.name == "report_result":
                report = b.input
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": "Recorded."})
            elif calls >= MAX_TOOL_CALLS:
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": "Call limit reached. Call report_result now.", "is_error": True})
            else:
                calls += 1
                code = b.input.get("code") if isinstance(b.input, dict) else None
                if not isinstance(code, str):
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": "Missing 'code'.", "is_error": True})
                    continue
                out, dt = run_code(code, work, calls)
                exec_s += dt
                log.write(json.dumps({"exec": calls, "secs": round(dt, 1), "out": out}) + "\n"); log.flush()
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": out})
        msgs.append({"role": "user", "content": results})
        if report is not None:
            break
    pi, po, pr = PRICE[mkey]
    cost = (usage["inp"] * pi + usage["cw"] * pi * 1.25 + usage["cr"] * pr + usage["out"] * po) / 1e6
    verdict = score(truth, report)
    row = dict(run=run_id, model=mkey, kind=kind, idx=idx, seed=seed, verdict=verdict, report=report, truth=truth,
               tool_calls=calls, turns=turns, stop=stop, exec_s=round(exec_s, 1), wall_s=round(time.time() - t0, 1),
               usage=usage, cost_usd=round(cost, 4), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps({k: row[k] for k in ("run", "verdict", "tool_calls", "wall_s", "cost_usd")}), json.dumps(report))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
