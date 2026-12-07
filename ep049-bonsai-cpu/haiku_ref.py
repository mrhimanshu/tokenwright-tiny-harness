"""EP049 reference: Claude Haiku 5.5 through the same tiny harness v2 on the same 4 tasks, 3 reps. Writes haiku_results.jsonl."""
import json, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
EP005 = os.path.join(HERE, "..", "..", "EP005-agent-harness", "lab")
sys.path.insert(0, EP005)
import tiny_harness as th
from race import TASKS, TOK  # race sets ANTHROPIC_API_KEY from ~/.config/anthropic/key
MODEL = sys.argv[1] if len(sys.argv) > 1 else "claude-haiku-5-5"
for rep in (1, 2, 3):
    for task in ("t2_slug", "t3_page", "t4_cli", "t5_rename"):
        d = os.path.join(HERE, "runs", f"api-{MODEL}-{task}-{rep}-{time.time_ns()}")
        shutil.copytree(os.path.join(EP005, "tasks", task), d, ignore=shutil.ignore_patterns("__pycache__"))
        cwd = os.getcwd(); os.chdir(d); t = time.time()
        try:
            turns, usage = th.agent(TASKS[task], model=MODEL, cache=True, tools=th.TOOLS_V2)
            err = None
        except Exception as e:
            turns, usage, err = None, [], repr(e)[:300]
        secs = time.time() - t; os.chdir(cwd)
        ok = subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=d, capture_output=True).returncode == 0
        tok = {k: sum((u.get(k) or 0) for u in usage) for k in TOK}
        row = dict(model=MODEL, task=task, rep=rep, passed=ok, turns=turns, wall_s=round(secs, 1), tokens=tok, error=err,
                   ts=time.strftime("%FT%TZ", time.gmtime()))
        open(os.path.join(HERE, "haiku_results.jsonl"), "a").write(json.dumps(row) + "\n")
        print(task, rep, ok, turns, row["wall_s"], tok, flush=True)
