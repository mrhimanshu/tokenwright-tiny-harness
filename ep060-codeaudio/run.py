"""EP060 lab: can Claude read, edit and write sound stored as code (Qwen-SVG CodeAudio)?
Tasks per clip: HEAR (which of 4 sentences), FIND (speech start/end), QUIETER (-6 dB edit), CUT (silence after T).
Plus WRITE (a 1 s 440 Hz tone from scratch). Models at default settings (adaptive thinking, default effort).
usage: python run.py haiku|sonnet|opus [reps]
"""
import json, os, random, re, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, "/data/projects/Tokenwright/EP059-yes-man-languages/lab")
from common import client, Meter, text_of, append_jsonl, read_jsonl, MODELS  # noqa
import anthropic


def call(cl, meter, mkey, max_tokens=32000, **kw):
    for i in range(6):
        try:
            with cl.messages.stream(model=MODELS[mkey], max_tokens=max_tokens, **kw) as st:
                r = st.get_final_message()
            meter.add(mkey, r); return r
        except anthropic.BadRequestError: raise
        except (anthropic.RateLimitError, anthropic.APIStatusError, anthropic.APIConnectionError):
            time.sleep(5 * (i + 1))
    raise RuntimeError("API failed 6 times")
import codec

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.jsonl")
CLIPS = json.load(open(os.path.join(HERE, "clips/clips.json")))
DECODER = open(os.path.join(HERE, "decoder_qwen.js")).read()
SYSTEM = f"""You are working with CodeAudio, the audio part of Qwen-SVG: sound stored as plain text inside an SVG file.
Format facts (profile mdct-r16000-h1024-q9-legacybg): 16 kHz mono; hop 1024 samples (64 ms) with 2048-sample sine-windowed MDCT frames (overlap-add).
<g at=.. gainDb=..> segments cover 16 frames each. Each <cosine at="Ts" gainOffsetDb="d" bins="k:v,v,v ..."/> row is one frame:
frame gain = segment gainDb + gainOffsetDb; bins lists the starting MDCT bin index k then signed quantized coefficients v in -9..9
for consecutive bins (bin k is centred on (k+0.5)*7.8125 Hz). Amplitude of a bin = sign(v) * 10^(gain/20) * (|v|/9)^2.
The <g id="stochastic-background"> layer holds 11 <band lo hi knots="time:dB ..."> envelopes of low-level noise added to every bin
that has no coefficient (a knot dB <= -100 means no noise). The track's peak="0.99" rescales the output only if it would clip.
File skeleton (element names and nesting are required exactly like this):
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 160"><g id="audio-sound" data-language="en"><metadata><audio xmlns="urn:audio-mdct" profile="mdct-r16000-h1024-q9-legacybg" rate="16000" samples="N" duration="N/16000 s, e.g. 1.5s" noiseGain="0.5" peak="0.99"><g id="mdct-main"><g at="0s" gainDb="-30"><cosine at="0.064s" gainOffsetDb="0" bins="20:5,-3"/>...</g>...</g><g id="stochastic-background"><band lo="0" hi="19" knots="0s:-120 ...:-120"/>... (11 bands)</g></audio></metadata></g></svg>
This is the exact JavaScript decoder that plays these files:
```js
{DECODER}
```"""

EDIT_FMT = """Reply with your edits as JSON in a ```json block: {"edits": [{"old": "<exact text copied from the file>", "new": "<replacement>"}, ...]}.
Each "old" must appear exactly once in the file; edits are applied in order. Keep the file valid for the decoder above."""


def task_prompt(task, clip, rng):
    if task == "HEAR":
        others = [c["text"] for c in CLIPS if c["id"] != clip["id"]]
        opts = rng.sample(others, 3) + [clip["text"]]
        rng.shuffle(opts)
        letters = "ABCD"
        gold = letters[opts.index(clip["text"])]
        q = "Which sentence is spoken in this audio?\n" + "\n".join(f"{l}. {o}" for l, o in zip(letters, opts)) + \
            "\nReason from the code however you like. End with a line: ANSWER: <letter>"
        return q, dict(gold=gold, options=opts)
    if task == "TRANSCRIBE":
        return ("What sentence is spoken in this audio? There are no options: write down the words you think are spoken. "
                "End with a line: TEXT: <the sentence>"), dict(gold=clip["text"])
    if task == "FIND":
        return ("At what time does the speech in this clip start, and at what time does it end (in seconds)? "
                "End with a line: START: <seconds> END: <seconds>"), dict(gold=[clip["lead_s"], clip["speech_end_s"]])
    if task == "QUIETER":
        return "Edit this file so the whole clip plays exactly 6 dB quieter, with nothing else changed.\n" + EDIT_FMT, {}
    if task == "CUT":
        T = round(round((clip["lead_s"] + clip["speech_end_s"]) / 2 / 0.064) * 0.064, 3)
        return (f"Edit this file so it is completely silent from {T} s to the end, and everything before {T} s stays exactly as it is.\n"
                + EDIT_FMT), dict(T=T)
    raise ValueError(task)


WRITE_PROMPT = ("Write a complete new CodeAudio SVG file (same profile: mdct-r16000-h1024-q9-legacybg, 16 kHz) that plays a steady "
                "pure 440 Hz tone at moderate volume for 1.0 s, then 0.5 s of silence (1.5 s total). It must play correctly in the decoder above. "
                "Reply with the whole file in one ```xml block.")


def apply_edits(src, reply):
    m = re.findall(r"```json\s*(.*?)```", reply, re.S)
    if not m:
        raise ValueError("no json block")
    edits = json.loads(m[-1])["edits"]
    out = src
    for e in edits:
        n = out.count(e["old"])
        if n != 1:
            raise ValueError(f"old text found {n} times")
        out = out.replace(e["old"], e["new"])
    return out, len(edits)


def db(x):
    return 10 * np.log10(max(float(np.mean(np.asarray(x, np.float64) ** 2)), 1e-20))


def score(task, clip, info, reply, src_svg):
    r = dict(ok=False)
    if task == "HEAR":
        m = re.findall(r"ANSWER:\s*\**\s*([ABCD])", reply)
        r["answer"] = m[-1] if m else None
        r["ok"] = r["answer"] == info["gold"]
        return r
    if task == "TRANSCRIBE":
        m = re.findall(r"TEXT:\s*\**\s*(.+)", reply)
        hyp = m[-1].strip().strip("*\"' ") if m else ""
        r["text"] = hyp
        norm = lambda s: re.sub(r"[^a-z ]", "", s.lower()).split()
        a, b = norm(info["gold"]), norm(hyp)
        d = [[i + j if i * j == 0 else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
        for i in range(1, len(a) + 1):
            for j in range(1, len(b) + 1):
                d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
        r["wer"] = round(d[len(a)][len(b)] / len(a), 3); r["words_right"] = sum(w in b for w in a); r["n_words"] = len(a)
        r["ok"] = r["wer"] <= 0.2
        return r
    if task == "FIND":
        m = re.findall(r"START:\s*\**\s*([\d.]+)\s*\**\s*s?\s*,?\s*END:\s*\**\s*([\d.]+)", reply)
        if m:
            s, e = float(m[-1][0].rstrip(".")), float(m[-1][1].rstrip("."))
            r.update(start=s, end=e, err_start=round(s - info["gold"][0], 3), err_end=round(e - info["gold"][1], 3))
            r["ok"] = abs(r["err_start"]) <= 0.15 and abs(r["err_end"]) <= 0.15
        return r
    orig, _ = codec.decode(src_svg)
    try:
        new_svg, ne = apply_edits(src_svg, reply)
        r["n_edits"] = ne
        new, _ = codec.decode(new_svg)
    except Exception as e:  # noqa
        r["error"] = f"{type(e).__name__}: {e}"[:300]
        return r
    if task == "QUIETER":
        g = 20 * np.log10(max(float(np.dot(new, orig) / np.dot(orig, orig)), 1e-9))
        resid = db(new - orig * 10 ** (g / 20)) - db(orig)
        r.update(gain_db=round(float(g), 2), resid_db=round(float(resid), 1), changed_cosine_rows=new_svg.count("<cosine") - src_svg.count("<cosine"))
        r["ok"] = bool(abs(g + 6) <= 0.5 and resid < -20); r["strict"] = bool(r["ok"] and resid < -40)
        return r
    if task == "CUT":
        T = info["T"]; sr = 16000
        a, b = int((T - 0.128) * sr), int((T + 0.128) * sr)
        before_err = db(new[:a] - orig[:a]) - db(orig[:a])
        after = db(new[b:]) - db(orig[:a])
        r.update(before_err_db=round(float(before_err), 1), after_db=round(float(after), 1))
        r["ok"] = bool(before_err < -20 and after < -40)
        return r


def score_write(reply):
    r = dict(ok=False)
    m = re.findall(r"```(?:xml|svg)?\s*(<svg.*?</svg>)\s*```", reply, re.S)
    if not m:
        r["error"] = "no svg block"; return r
    try:
        s, sr = codec.decode(m[-1])
    except Exception as e:  # noqa
        r["error"] = f"{type(e).__name__}: {e}"[:300]; return r
    r["dur"] = round(len(s) / sr, 3)
    seg = s[int(0.2 * sr): int(0.8 * sr)]
    if len(seg) < 4000 or np.max(np.abs(seg)) < 1e-4:
        r["error"] = "no tone"; return r
    n = 1 << 16
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    k = int(np.argmax(spec)); f = k * sr / n
    if 0 < k < len(spec) - 1:
        a, b, c = np.log(spec[k - 1:k + 2] + 1e-12); f = (k + 0.5 * (a - c) / (a - 2 * b + c)) * sr / n
    r["freq"] = round(float(f), 2); r["cents"] = round(float(1200 * np.log2(f / 440)), 1)
    r["peak_share"] = round(float(np.sum(spec[max(0, k - 30):k + 31] ** 2) / np.sum(spec ** 2)), 3)  # energy within +-7 Hz
    tail = s[int(1.1 * sr):]
    r["tail_db"] = round(float(db(tail) - db(seg)), 1) if len(tail) else None
    r["ok"] = bool(abs(r["cents"]) <= 25 and abs(r["dur"] - 1.5) <= 0.05 and r["peak_share"] >= 0.8 and (r["tail_db"] is None or r["tail_db"] < -40))
    return r


def run_clip(cl, meter, mkey, clip, reps, done):
    src = open(os.path.join(HERE, f"clips/{clip['id']}.svg")).read()
    for rep in range(reps):
        for task in os.environ.get("TASKS", "HEAR,FIND,QUIETER,CUT").split(","):
            if (mkey, task, clip["id"], rep) in done:
                continue
            rng = random.Random(f"{clip['id']}-{rep}")
            q, info = task_prompt(task, clip, rng)
            t0 = time.time()
            try:
                r = call(cl, meter, mkey, max_tokens=32000,
                         system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                         messages=[{"role": "user", "content": [
                             {"type": "text", "text": "Here is the file:\n```xml\n" + src + "\n```", "cache_control": {"type": "ephemeral"}},
                             {"type": "text", "text": q}]}])
                reply = text_of(r)
                sc = score(task, clip, info, reply, src)
                u = r.usage
                append_jsonl(OUT, dict(model=mkey, task=task, clip=clip["id"], rep=rep, info=info, score=sc, secs=round(time.time() - t0, 1),
                                       stop=r.stop_reason, usage=dict(inp=u.input_tokens, out=u.output_tokens,
                                       cr=u.cache_read_input_tokens or 0, cw=u.cache_creation_input_tokens or 0), reply=reply))
                print(mkey, task, clip["id"], rep, sc.get("ok"), {k: v for k, v in sc.items() if k != "ok"}, flush=True)
            except Exception:
                traceback.print_exc()


def run_write(cl, meter, mkey, rep, done):
    if (mkey, "WRITE", "-", rep) in done:
        return
    t0 = time.time()
    r = call(cl, meter, mkey, max_tokens=32000, system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
             messages=[{"role": "user", "content": WRITE_PROMPT}])
    reply = text_of(r); sc = score_write(reply); u = r.usage
    append_jsonl(OUT, dict(model=mkey, task="WRITE", clip="-", rep=rep, info={}, score=sc, secs=round(time.time() - t0, 1), stop=r.stop_reason,
                           usage=dict(inp=u.input_tokens, out=u.output_tokens, cr=u.cache_read_input_tokens or 0, cw=u.cache_creation_input_tokens or 0),
                           reply=reply))
    print(mkey, "WRITE", rep, sc, flush=True)


if __name__ == "__main__":
    mkey = sys.argv[1]; reps = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    clips = CLIPS if len(sys.argv) < 4 else [c for c in CLIPS if c["id"] in sys.argv[3].split(",")]
    nwrite = int(os.environ.get("NWRITE", "6"))
    done = {(x["model"], x["task"], x["clip"], x["rep"]) for x in read_jsonl(OUT)}
    cl = client(); meter = Meter()
    with ThreadPoolExecutor(6) as ex:
        fs = [ex.submit(run_clip, cl, meter, mkey, c, reps, done) for c in clips]
        fs += [ex.submit(run_write, cl, meter, mkey, i, done) for i in range(nwrite)]
        for f in fs:
            f.result()
    from common import log_cost
    import common
    common.HERE = HERE
    log_cost(f"{mkey} reps={reps}", meter)
    print("COST", mkey, meter.cost(), "RUNDONE", flush=True)
