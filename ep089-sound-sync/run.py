"""usage: python run.py <model> <kind> <seed> <fps> [arm]  -> appends results.jsonl
Sends a silent synthetic clip as timestamped frames; asks for the exact time of every impact (for sound effects).
arm: plain (default)"""
import base64, io, json, os, re, sys, time, fcntl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic
from scenes import scene, DUR
PRICE = {"claude-sonnet-5-6": (2, 10), "claude-haiku-5-5": (0.1, 0.5), "claude-opus-5-6": (4, 20)}  # $/M in/out (EP081 table, 22 Dec 2026)
SHORT = {"claude-sonnet-5-6": "s56", "claude-haiku-5-5": "h55", "claude-opus-5-6": "o56"}
C = anthropic.Anthropic()
EARLY, LATE = 0.045, 0.125   # ITU-R BT.1359 detectability: sound early > 45 ms or late > 125 ms is noticeable

def frames(s, fps):
    n = int(round(DUR * fps)); return [k / fps for k in range(n)]

def content(s, fps, arm):
    c = [dict(type="text", text=(f"Below are the frames of a {DUR:.0f}-second silent video clip, sampled at {fps} frames per second "
          f"(one frame every {1000/fps:.0f} ms). Each frame comes right after its timestamp. The clip shows {s['desc']}."))]
    for t in frames(s, fps):
        b = io.BytesIO(); s["draw"](t).save(b, "PNG")
        c.append(dict(type="text", text=f"t = {t:.3f} s"))
        c.append(dict(type="image", source=dict(type="base64", media_type="image/png", data=base64.b64encode(b.getvalue()).decode())))
    c.append(dict(type="text", text=(f"I'm adding sound effects to this clip and they have to land exactly in sync with the picture. "
          f"Give me the exact time of {s['what']}, in seconds to the millisecond. Contacts can happen between two frames, so estimate the real moment of contact, "
          f"not just the nearest frame. End your reply with one line of JSON like {{\"events\": [1.234, 2.345]}} listing every contact time in order.")))
    return c

def ask(model, c):
    kw = dict(model=model, max_tokens=16000, messages=[dict(role="user", content=c)])
    for i in range(6):
        try:
            with C.messages.stream(**kw) as st: return st.get_final_message()
        except Exception as e:
            print("retry", repr(e)[:300], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit("API failed")

def score(true, pred, win=0.25):
    pairs = sorted(((abs(p - t), i, j) for i, t in enumerate(true) for j, p in enumerate(pred) if abs(p - t) <= win))
    ui, uj, m = set(), set(), {}
    for d, i, j in pairs:
        if i in ui or j in uj: continue
        ui.add(i); uj.add(j); m[i] = pred[j] - true[i]
    errs = [m.get(i) for i in range(len(true))]
    sync = sum(1 for e in errs if e is not None and -EARLY <= e <= LATE)
    return dict(errs=[None if e is None else round(e, 4) for e in errs], matched=len(m), synced=sync, extra=len(pred) - len(m), missed=len(true) - len(m))

def main():
    model, kind, seed, fps = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
    arm = sys.argv[5] if len(sys.argv) > 5 else "plain"
    fps = int(fps) if fps == int(fps) else fps
    tag = f"{SHORT[model]}_{arm}_{kind}_s{seed}_f{fps}"
    out = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
    if os.path.exists(out) and any(json.loads(l)["tag"] == tag for l in open(out)): return
    s = scene(kind, seed); c = content(s, fps, arm); t0 = time.time()
    r = ask(model, c); text = "".join(getattr(b, "text", "") for b in r.content); u = r.usage
    pin, pout = PRICE[model]; cost = (u.input_tokens * pin + u.output_tokens * pout) / 1e6
    pred = None
    for mm in reversed(re.findall(r"\{[^{}]*\"events\"[^{}]*\}", text)):
        try: pred = [float(x) for x in json.loads(mm)["events"]]; break
        except Exception: pass
    os.makedirs(os.path.join(HERE, "files"), exist_ok=True)
    json.dump(dict(reply=text, stop=r.stop_reason, true=s["events"]), open(os.path.join(HERE, "files", tag + ".json"), "w"))
    sc = score(s["events"], sorted(pred) if pred else []) if pred is not None else dict(errs=[None] * len(s["events"]), matched=0, synced=0, extra=0, missed=len(s["events"]), noparse=True)
    rec = dict(tag=tag, model=model, arm=arm, kind=kind, seed=seed, fps=fps, n_frames=len(frames(s, fps)), true=[round(x, 4) for x in s["events"]], pred=pred,
               in_tok=u.input_tokens, out_tok=u.output_tokens, stop=r.stop_reason, cost=round(cost, 5), secs=round(time.time() - t0, 1), **sc)
    with open(out, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(json.dumps(rec) + "\n")
    print(f"{tag}: synced {sc['synced']}/{len(s['events'])} extra {sc['extra']} errs {sc['errs']} in={u.input_tokens} ${cost:.4f}", flush=True)

if __name__ == "__main__": main()
