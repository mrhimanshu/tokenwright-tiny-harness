"""EP051: same UI task, four kinds of input. Writes outputs/<model>/<design>/<arm>_<rep>.html + results.jsonl (usage)."""
import anthropic, base64, json, os, re, sys, time, pathlib, concurrent.futures as cf
key = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
client = anthropic.Anthropic(api_key=key, max_retries=4)
MODEL = sys.argv[1] if len(sys.argv) > 1 else "claude-sonnet-5-5"
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
DESIGNS = ["pricing", "signin", "usage"]
ARMS = ["screenshot", "messy", "clean", "clean_shot"]
TOKENS = open("designs/tokens.css").read()
SYSTEM = "You are a senior frontend engineer working in the acme-web codebase."

def content(design, arm):
    d = pathlib.Path("inputs") / design
    w = json.load(open(d / "frame.json"))["w"]
    task = (f"Implement the design below as one self-contained HTML file. The frame is {w}px wide and is the whole page "
            "(the page background is the frame's background). Use our codebase's design system: link `tokens.css` "
            "(it is in the same folder; its contents are below) and use its tokens. Keep the code maintainable and responsive. "
            "Return only the HTML, in one ```html code block.\n\n<tokens.css>\n" + TOKENS + "\n</tokens.css>\n")
    blocks = [{"type": "text", "text": task}]
    shot = {"type": "image", "source": {"type": "base64", "media_type": "image/png",
            "data": base64.b64encode(open(d / "screenshot.png", "rb").read()).decode()}}
    if arm == "screenshot":
        blocks += [{"type": "text", "text": "Screenshot of the selected Figma frame (1x):"}, shot]
    else:
        ctx = (d / ("messy_design_context.jsx" if arm == "messy" else "clean_design_context.jsx")).read_text()
        vars_ = "{}" if arm == "messy" else (d / "variable_defs.json").read_text()
        blocks.append({"type": "text", "text": "Figma MCP `get_design_context` output for the selected frame (React + Tailwind reference; "
                       "translate it to our stack):\n```jsx\n" + ctx + "```\n\nFigma MCP `get_variable_defs` output:\n```json\n" + vars_ + "\n```"})
        if arm == "clean_shot":
            blocks += [{"type": "text", "text": "Figma MCP `get_screenshot` of the same frame (1x):"}, shot]
    return blocks

def job(design, arm, rep):
    out = pathlib.Path("outputs") / MODEL / design / f"{arm}_{rep}.html"
    if out.exists():
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    t = time.time()
    with client.messages.stream(model=MODEL, max_tokens=32000, system=SYSTEM,
                                messages=[{"role": "user", "content": content(design, arm)}]) as s:
        msg = s.get_final_message()
    text = "".join(b.text for b in msg.content if b.type == "text")
    m = re.search(r"```html\s*(.*?)```", text, re.S)
    html = m.group(1) if m else text
    out.write_text(html)
    rec = dict(model=MODEL, design=design, arm=arm, rep=rep, stop=msg.stop_reason, secs=round(time.time() - t, 1),
               in_tok=msg.usage.input_tokens, out_tok=msg.usage.output_tokens, html_chars=len(html),
               ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    with open("results_calls.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec

jobs = [(d, a, r) for r in range(REPS) for d in DESIGNS for a in ARMS]
with cf.ThreadPoolExecutor(4) as ex:
    for fut in cf.as_completed([ex.submit(job, *j) for j in jobs]):
        try:
            r = fut.result()
            if r: print(r["design"], r["arm"], r["rep"], r["stop"], r["secs"], r["in_tok"], r["out_tok"], flush=True)
        except Exception as e:
            print("ERR", repr(e)[:300], flush=True)
print("RUNDONE")
