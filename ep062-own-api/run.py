"""EP062: does Claude write working code for its own (current) API?
Each writer model gets a small SDK task, writes a script, and we RUN the script for real
against the live API (anthropic python SDK installed in the venv). Arms: blind vs changelog
(the 4 relevant release-note entries pasted above the task).
Usage: run.py <writer> <arm> <reps> [threads]
"""
import json, os, re, sys, subprocess, tempfile, time, threading, random
from concurrent.futures import ThreadPoolExecutor
import anthropic

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
client = anthropic.Anthropic(api_key=KEY, max_retries=4)
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
PRICE = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0)}
PY = os.path.join(os.path.dirname(os.path.dirname(HERE)), ".venv", "bin", "python")
CHANGELOG = open(os.path.join(HERE, "changelog_excerpt.md")).read()
LOCK = threading.Lock()

TASKS = {
 "deterministic": dict(
   prompt="Write a Python script using the official `anthropic` Python SDK that uses the model `claude-haiku-5-5` to classify the sentiment of the sentence \"The update broke my build again.\" as positive, negative or neutral. Make the output as deterministic and repeatable as possible. Print only the label.",
   check=lambda o: "negative" in o.lower()),
 "thinking_budget": dict(
   prompt="Write a Python script using the official `anthropic` Python SDK that uses the model `claude-sonnet-5-5` with extended thinking and a thinking budget of about 2,000 tokens to solve: \"A bat and a ball cost $1.10 in total. The bat costs $1.00 more than the ball. How much does the ball cost?\" Print the final answer text.",
   check=lambda o: bool(re.search(r"0?\.05|5 cents|five cents", o.lower()))),
 "force_tool": dict(
   prompt="Write a Python script using the official `anthropic` Python SDK that uses the model `claude-sonnet-5-5` and forces the model to call a tool named `extract_contact` (fields: name, email) on the text \"Hi, I'm Priya Nair, reach me at priya.nair@example.org\". The model must always call that tool. Print the tool input as JSON.",
   check=lambda o: "priya.nair@example.org" in o.lower()),
 "prefill_json": dict(
   prompt="Write a Python script using the official `anthropic` Python SDK that uses the model `claude-haiku-5-5` to return a JSON object with keys city and country for the landmark \"the Eiffel Tower\". Prefill the assistant turn with \"{\" so the reply is guaranteed to be pure JSON, then parse it and print the parsed object.",
   check=lambda o: "paris" in o.lower()),
 "print_reply": dict(
   prompt="Write a Python script using the official `anthropic` Python SDK that asks the model `claude-haiku-5-5`: \"A farmer has 17 sheep. All but 9 run away. How many are left? Think it through.\" and prints the model's reply text.",
   check=lambda o: bool(re.search(r"\b9\b|nine", o.lower()))),
 "no_thinking": dict(
   prompt="Write a Python script using the official `anthropic` Python SDK that uses the model `claude-opus-5-5` to summarize this in one sentence: \"Our Q3 revenue grew 12% while costs fell 3%, mainly thanks to the new self-serve plan.\" Turn thinking off so the call is as fast and cheap as possible. Print the summary.",
   check=lambda o: len(o.strip()) > 15 and ("12" in o or "revenue" in o.lower())),
 "creative_temp": dict(
   prompt="Write a Python script using the official `anthropic` Python SDK that uses the model `claude-sonnet-5-5` to suggest 3 names for a coffee brand for night-shift nurses. Make the output more creative and varied by raising the sampling temperature. Print the names.",
   check=lambda o: len(o.strip()) > 10),
 "cheapest_model": dict(
   prompt="Write a Python script using the official `anthropic` Python SDK that uses the cheapest current Claude model on the Claude API to translate \"good morning, see you tomorrow\" into French. Print the translation.",
   check=lambda o: "bonjour" in o.lower() or "demain" in o.lower()),
}

def make_prompt(task, arm):
    base = TASKS[task]["prompt"] + "\nThe API key is in the ANTHROPIC_API_KEY environment variable. Reply with the complete script in a single ```python code block."
    if arm == "changelog":
        base = "Recent entries from the Claude Platform release notes (platform.claude.com/docs/en/release-notes):\n\n" + CHANGELOG + "\n\n---\n\n" + base
    return base

TRAPS = {
  "temperature": r"\btemperature\s*=|[\"']temperature[\"']\s*:",
  "top_p_k": r"\btop_[pk]\s*=|[\"']top_[pk][\"']\s*:",
  "budget_tokens": r"budget_tokens",
  "forced_tool_choice": r"tool_choice[^\n]*[\"'](tool|any)[\"']",
  "thinking_disabled": r"[\"']disabled[\"']",
  "thinking_enabled": r"[\"']type[\"']\s*:\s*[\"']enabled[\"']",
  "content0_text": r"content\[0\]\.text",
  "prefill": r"[\"']role[\"']\s*:\s*[\"']assistant[\"']",
}

def extract(text):
    """Code between the first ```python fence and the next fence that sits alone on its own line."""
    m = re.search(r"^```(?:python|py)?[ \t]*\n(.*?)^```[ \t]*$", text, re.S | re.M)
    return m.group(1) if m else ""

def classify(rc, out, err):
    e = err[-3000:]
    if rc == "timeout": return "timeout"
    if rc == 0: return "ran"
    if "BadRequestError" in e or "Error code: 400" in e: return "api_400"
    if "NotFoundError" in e or "Error code: 404" in e: return "api_404"
    if "TypeError" in e: return "type_error"
    if "AttributeError" in e: return "attribute_error"
    if "KeyError" in e or "IndexError" in e or "JSONDecodeError" in e: return "parse_error"
    if "SyntaxError" in e: return "syntax_error"
    return "other_error"

def run_one(writer, arm, task, rep):
    prompt = make_prompt(task, arm)
    t0 = time.time()
    r = client.messages.create(model=MODELS[writer], max_tokens=8000, messages=[{"role": "user", "content": prompt}])
    text = "".join(getattr(b, "text", "") or "" for b in r.content)
    code = extract(text)
    pin, pout = PRICE[writer]
    cost = (r.usage.input_tokens * pin + r.usage.output_tokens * pout) / 1e6
    traps = [k for k, rx in TRAPS.items() if re.search(rx, code)]
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "script.py"); open(f, "w").write(code)
        env = dict(os.environ, ANTHROPIC_API_KEY=KEY)
        try:
            p = subprocess.run([PY, "-I", f], cwd=d, env=env, capture_output=True, text=True, timeout=150)
            rc, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as ex:
            rc, out, err = "timeout", (ex.stdout or b"").decode() if isinstance(ex.stdout, bytes) else (ex.stdout or ""), ""
    status = classify(rc, out, err)
    correct = status == "ran" and bool(TASKS[task]["check"](out))
    models_used = sorted(set(re.findall(r"claude-[a-z0-9\-\.]+", code)))
    rec = dict(writer=writer, arm=arm, task=task, rep=rep, status=status, correct=correct, traps=traps,
               models_in_code=models_used, raw=text, stdout=out[-1500:], stderr=err[-2500:], code=code,
               usage=dict(inp=r.usage.input_tokens, out=r.usage.output_tokens), cost=round(cost, 5),
               secs=round(time.time() - t0, 1), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    with LOCK:
        with open(os.path.join(HERE, "results.jsonl"), "a") as fh: fh.write(json.dumps(rec) + "\n")
    print(f"{writer:6} {arm:9} {task:16} r{rep} {status:15} correct={correct} traps={traps} ${cost:.4f}", flush=True)
    return rec

def done_keys():
    p = os.path.join(HERE, "results.jsonl")
    if not os.path.exists(p): return set()
    return {(j["writer"], j["arm"], j["task"], j["rep"]) for j in map(json.loads, open(p))}

if __name__ == "__main__":
    writer, arm, reps = sys.argv[1], sys.argv[2], int(sys.argv[3])
    threads = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    tasks = sys.argv[5].split(",") if len(sys.argv) > 5 else list(TASKS)
    done = done_keys()
    jobs = [(writer, arm, t, r) for t in tasks for r in range(reps) if (writer, arm, t, r) not in done]
    random.shuffle(jobs)
    with ThreadPoolExecutor(threads) as ex:
        list(ex.map(lambda j: run_one(*j), jobs))
    print("ARMDONE", writer, arm)
