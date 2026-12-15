"""EP066 lab: how many still frames does Claude need to understand a 10-second video?
(GPT-6.3 Astra, 11 Dec 2026: reads video natively "instead of extracting individual frames"; Claude only takes still images.)
usage: python run.py <model> <conds,comma> <reps> [tasks,comma]   conds: f1 f4 f8 f16 f32 f64 grid16
f<N> = N frames sampled evenly (t=(i+0.5)*10/N), each a separate 320x240 image with a "Frame i at t s" label.
grid16 = the same 16 frames shrunk to 160x120 and tiled 4x4 into ONE 640x480 image (about a quarter of the tokens).
One JSON line per (model, cond, task, variant, rep) in results.jsonl; skips done ones; jobs shuffled."""
import base64, io, json, os, random, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from PIL import Image, ImageDraw
from clips import NV, QUESTION, spec, frame, sample_times, DUR

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
THREADS = int(os.environ.get("THREADS", "8"))
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}  # same table as EP057-EP065
lock = threading.Lock()


def b64(im):
    buf = io.BytesIO(); im.save(buf, "PNG"); return base64.b64encode(buf.getvalue()).decode()


def img_block(im):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": b64(im)}}


def build(task, v, cond):
    s = spec(task, v)
    if cond.startswith("grid"):
        n = 16 if cond == "grid16" else 64; k_ = int(n ** .5)
        cw, ch = {"grid16": (160, 120), "grid64": (80, 60), "grid64L": (160, 120)}[cond]
        ts = sample_times(n); sheet = Image.new("RGB", (k_ * cw, k_ * ch))
        for i, t in enumerate(ts):
            sheet.paste(frame(task, v, t, s).resize((cw, ch), Image.BILINEAR), ((i % k_) * cw, (i // k_) * ch))
        g = ImageDraw.Draw(sheet)
        for k in range(1, k_):
            g.line([k * cw, 0, k * cw, k_ * ch], fill=(255, 255, 255)); g.line([0, k * ch, k_ * cw, k * ch], fill=(255, 255, 255))
        intro = (f"This image is a {k_}x{k_} grid of {n} frames sampled evenly from a {DUR:.0f}-second video clip, read left to right, top to bottom. "
                 f"Frame times in seconds: {', '.join(f'{t:g}' for t in ts)}.")
        return [{"type": "text", "text": intro}, img_block(sheet), {"type": "text", "text": QUESTION[task]}]
    n = int(cond[1:]); ts = sample_times(n)
    content = [{"type": "text", "text": f"Here {'is 1 frame' if n == 1 else f'are {n} frames'} sampled evenly from a {DUR:.0f}-second video clip, in time order."}]
    for i, t in enumerate(ts):
        content.append({"type": "text", "text": f"Frame {i + 1} at t={t:g} s:"}); content.append(img_block(frame(task, v, t, s)))
    content.append({"type": "text", "text": QUESTION[task]})
    return content


def parse(text):
    m = re.findall(r"ANSWER\W*[:\-]\s*(.+)", text, re.I)
    return m[-1].strip().strip("*`. ").lower() if m else ""


COLS = ["red", "green", "blue", "yellow", "magenta", "orange", "purple", "pink", "white", "none"]


def grade(task, ans, gold):
    if task == "bounce":
        m = re.search(r"\d+", ans); return bool(m) and int(m.group()) == gold
    if task == "spin":
        a = ans.replace("-", "").replace(" ", "")
        if "counterclockwise" in a or "anticlockwise" in a: return gold == "counterclockwise"
        return "clockwise" in a and gold == "clockwise"
    if task == "flash":
        a = ans.replace("purple", "magenta").replace("pink", "magenta")
        found = [c for c in COLS if re.search(rf"\b{c}\b", a)]
        return found[:1] == [gold]
    if task == "order":
        seq = re.findall(r"red|green|blue|yellow", ans); return ", ".join(seq) == gold
    if task == "race":
        found = re.findall(r"red|blue", ans); return found[:1] == [gold]


def cost(u, model):
    pr = PRICE[next(k for k in PRICE if k in model)]
    return (u["input_tokens"] * pr[0] + u["output_tokens"] * pr[1]) / 1e6


def ask(client, model, task, v, cond):
    t0 = time.time()
    r = client.messages.create(model=model, max_tokens=16000, messages=[{"role": "user", "content": build(task, v, cond)}])
    text = "".join(getattr(b, "text", "") or "" for b in r.content)
    u = {"input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens}
    return dict(text=text, usage=u, thinking=any(b.type == "thinking" for b in r.content), stop=r.stop_reason, secs=round(time.time() - t0, 2))


def main():
    model, conds, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    tasks = sys.argv[4].split(",") if len(sys.argv) > 4 else list(NV)
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            x = json.loads(l); done.add((x["model"], x["cond"], x["task"], x["v"], x["rep"]))
    jobs = [(c, t, v, r) for r in range(reps) for c in conds for t in tasks for v in range(NV[t]) if (model, c, t, v, r) not in done]
    random.seed(66); random.shuffle(jobs)
    print(len(jobs), "jobs", flush=True)
    client = anthropic.Anthropic(max_retries=8)
    tot = [0.0, 0, 0]

    def one(j):
        c, t, v, r = j
        if tot[0] > BUDGET: return
        try:
            x = ask(client, model, t, v, c)
        except Exception as ex:
            print("ERR", c, t, v, str(ex)[:200], flush=True); return
        gold = spec(t, v)["answer"]; ans = parse(x["text"])
        rec = dict(model=model, cond=c, task=t, v=v, rep=r, gold=gold, answer=ans, correct=grade(t, ans, gold),
                   cost=round(cost(x["usage"], model), 6), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **x)
        with lock:
            open(OUT, "a").write(json.dumps(rec) + "\n"); tot[0] += rec["cost"]; tot[1] += 1; tot[2] += rec["correct"]
            if tot[1] % 25 == 0: print(f"{tot[1]} done  {tot[2]} correct  ${tot[0]:.3f}", flush=True)

    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(one, jobs))
    print(f"DONE {model} {tot[1]} runs {tot[2]} correct ${tot[0]:.3f}", flush=True)


if __name__ == "__main__":
    main()
