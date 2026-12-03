"""EP045: end-of-speech -> first reply audio for a DIY voice agent.
User audio (16 kHz pcm) is streamed to Soniox STT in 20 ms chunks at real-time pace, like a live mic.
On the first <end> token we call Claude; its text goes to Soniox real-time TTS; we time the first audio chunk.
Usage: bench.py ROUNDS OUT.jsonl [arm,arm]"""
import asyncio, base64, json, random, sys, time, uuid
import numpy as np, websockets, anthropic
from common import soniox_key, anthropic_key, STT_WS, TTS_WS, SR, tts_rest

EP_DEFAULT = {"enable_endpoint_detection": True}
EP_TUNED = {"enable_endpoint_detection": True, "endpoint_latency_adjustment_level": 2,
            "endpoint_sensitivity": 0.3, "max_endpoint_delay_ms": 1500}   # Soniox docs' low-latency start point
EP_MAX = {"enable_endpoint_detection": True, "endpoint_latency_adjustment_level": 3,
          "endpoint_sensitivity": 0.5, "max_endpoint_delay_ms": 500}       # every knob at its fastest
H, S = "claude-haiku-5-5", "claude-sonnet-5-5"
OFF = {H: {"type": "disabled"}, S: {"type": "between_tools"}}
ARMS = {  # endpoint cfg, model, mode
    "naive":        (EP_DEFAULT, H, "naive"),     # wait full reply, then REST TTS whole file, cold connections
    "stream_cold":  (EP_DEFAULT, H, "cold"),      # streaming, but TTS socket opened only when the reply starts
    "stream":       (EP_DEFAULT, H, "warm"),      # streaming everything, sockets pre-opened
    "tuned":        (EP_TUNED, H, "warm"),
    "tuned_sonnet": (EP_TUNED, S, "warm"),
    "max":          (EP_MAX, H, "warm"),
    "max_ack":      (EP_MAX, H, "ack"),
    "tuned_ack":    (EP_TUNED, H, "ack"),          # added after the hesitation run showed EP_MAX cuts callers off           # instant "Okay." while Claude starts (Google: "acknowledges the user right away")
}
SYSTEM = ("You are a phone voice assistant. Reply in one or two short spoken sentences, plain words, no lists or markdown. "
          "You can't look anything up, so give a brief, plausible, helpful answer or say what you'd need.")
KEY = soniox_key()
HDR = {"Authorization": f"Bearer {KEY}"}
import os
meta = json.load(open(os.environ.get("META", "utts/meta.json")))
if os.environ.get("ONLY"): meta = {k: v for k, v in meta.items() if k in os.environ["ONLY"].split(",")}
AUDIO = {u: np.fromfile(f"utts/{u}.pcm", dtype=np.int16) for u in meta}
warm_client = anthropic.AsyncAnthropic(api_key=anthropic_key())

def tts_cfg(sid):
    return {"stream_id": sid, "model": "tts-rt-v2", "language": "en", "voice": "Juliet",
            "audio_format": "pcm_s16le", "sample_rate": 24000}

async def turn(arm, uid):
    ep, model, mode = ARMS[arm]
    m = meta[uid]; x = AUDIO[uid]
    R = {"arm": arm, "utt": uid, "model": model, "pause": m["pause"], "ts": time.time()}
    tts_ws = None
    if mode in ("warm", "ack"):
        tts_ws = await websockets.connect(TTS_WS, additional_headers=HDR, max_size=None)
    stt = await websockets.connect(STT_WS, additional_headers=HDR, max_size=None)
    await stt.send(json.dumps({"model": "stt-rt-v6", "audio_format": "pcm_s16le", "sample_rate": SR,
                               "num_channels": 1, "language_hints": ["en"], **ep}))
    ends, final_txt, first_tok = [], [], [None]
    got_end = asyncio.Event()
    t0 = time.perf_counter() + 0.05
    t_speech_end = t0 + m["speech_end_s"]
    async def rx():
        try:
            async for msg in stt:
                r = json.loads(msg); now = time.perf_counter()
                if r.get("error_code"): R["stt_error"] = r.get("error_message"); got_end.set(); return
                for tk in r.get("tokens", []):
                    if first_tok[0] is None: first_tok[0] = now
                    if tk.get("is_final"):
                        if tk["text"] == "<end>":
                            ends.append(now); got_end.set()
                        elif not ends:
                            final_txt.append(tk["text"])
                if r.get("finished"): return
        except websockets.ConnectionClosed:
            pass
    rx_task = asyncio.create_task(rx())
    CH = int(0.02 * SR); k = 0
    pad = np.zeros(int(3.5 * SR), np.int16)
    full = np.concatenate([x, pad])
    while k * CH < len(full):
        due = t0 + (k + 1) * 0.02
        d = due - time.perf_counter()
        if d > 0: await asyncio.sleep(d)
        await stt.send(full[k*CH:(k+1)*CH].tobytes()); k += 1
        if got_end.is_set(): break
    if not got_end.is_set():
        try: await asyncio.wait_for(got_end.wait(), 1.0)
        except asyncio.TimeoutError: pass
    if not ends:
        R["error"] = R.get("stt_error", "no endpoint"); await stt.close(); rx_task.cancel()
        if tts_ws: await tts_ws.close()
        return R
    t_end = ends[0]
    user_text = "".join(final_txt).strip()
    R.update(transcript=user_text, endpoint_ms=(t_end - t_speech_end) * 1000,
             premature=t_end < t_speech_end - 0.05)
    asyncio.create_task(_close(stt, rx_task))
    msgs = [{"role": "user", "content": user_text or "(silence)"}]
    t_first_audio = None; reply = []
    if mode == "naive":
        cli = anthropic.AsyncAnthropic(api_key=anthropic_key())   # fresh client = cold TLS
        r = await cli.messages.create(model=model, max_tokens=120, system=SYSTEM, thinking=OFF[model], messages=msgs)
        t_llm = time.perf_counter()
        text = "".join(b.text for b in r.content if b.type == "text"); reply.append(text)
        R["llm_full_ms"] = (t_llm - t_end) * 1000
        audio = await asyncio.to_thread(tts_rest, text, "Juliet", 24000)
        t_first_audio = time.perf_counter()
        R["tts_ms"] = (t_first_audio - t_llm) * 1000
        R["reply_audio_s"] = len(audio) / 2 / 24000
        await cli.close()
    else:
        sid = str(uuid.uuid4())
        first_audio = asyncio.Event(); audio_bytes = [0]; times = {}
        need = 2 if mode == "ack" else 1; term = [0]
        async def tts_rx(ws):
            try:
                async for msg in ws:
                    r = json.loads(msg)
                    if r.get("error_code"): R["tts_error"] = r.get("error_message"); first_audio.set(); return
                    if r.get("audio"):
                        now = time.perf_counter()
                        if "first" not in times: times["first"] = now; first_audio.set()
                        if r.get("stream_id") == sid and "reply_first" not in times: times["reply_first"] = now
                        audio_bytes[0] += len(base64.b64decode(r["audio"]))
                    if r.get("terminated"):
                        term[0] += 1
                        if term[0] >= need: return
            except websockets.ConnectionClosed:
                pass
        started = [False]; rx2 = [None]
        async def tts_send(text, end=False):
            nonlocal tts_ws
            if not started[0]:
                if tts_ws is None:
                    tts_ws = await websockets.connect(TTS_WS, additional_headers=HDR, max_size=None)
                if rx2[0] is None: rx2[0] = asyncio.create_task(tts_rx(tts_ws))
                await tts_ws.send(json.dumps(tts_cfg(sid)))
                started[0] = True; times["first_text"] = time.perf_counter()
            await tts_ws.send(json.dumps({"text": text, "text_end": end, "stream_id": sid}))
        if mode == "ack":   # separate, already-finished stream for the filler word
            rx2[0] = asyncio.create_task(tts_rx(tts_ws))
            times["ack_sent"] = time.perf_counter()
            await tts_ws.send(json.dumps(tts_cfg(sid + "-ack")))
            await tts_ws.send(json.dumps({"text": "Okay.", "text_end": True, "stream_id": sid + "-ack"}))
        async with warm_client.messages.stream(model=model, max_tokens=120, system=SYSTEM,
                                               thinking=OFF[model], messages=msgs) as st:
            async for ev in st.text_stream:
                if "ttft" not in times: times["ttft"] = time.perf_counter()
                reply.append(ev); await tts_send(ev)
        times["llm_done"] = time.perf_counter()
        await tts_send("", end=True)
        # we only need the first audio chunk (and, for ack, the reply's first chunk); don't wait for the whole reply
        t_lim = time.perf_counter() + 15
        while time.perf_counter() < t_lim and not rx2[0].done():
            if "first" in times and (mode != "ack" or "reply_first" in times): break
            await asyncio.sleep(0.01)
        if "first" not in times: R["tts_error"] = R.get("tts_error", "timeout")
        rx2[0].cancel()
        t_first_audio = times.get("first")
        R["llm_ttft_ms"] = (times["ttft"] - t_end) * 1000
        R["llm_full_ms"] = (times["llm_done"] - t_end) * 1000
        R["tts_ttfa_ms"] = ((t_first_audio - times["first_text"]) * 1000) if t_first_audio else None
        R["reply_audio_s"] = audio_bytes[0] / 2 / 24000
        if "ack_sent" in times and "first" in times: R["ack_ttfa_ms"] = (times["first"] - times["ack_sent"]) * 1000
        if "reply_first" in times: R["reply_audio_after_end_ms"] = (times["reply_first"] - t_end) * 1000
        await tts_ws.close()
    R["reply"] = "".join(reply)
    if t_first_audio:
        R["total_ms"] = (t_first_audio - t_speech_end) * 1000
        R["after_endpoint_ms"] = (t_first_audio - t_end) * 1000
    return R

async def _close(ws, task):
    try:
        await ws.send(""); await asyncio.wait_for(task, 3)
    except Exception:
        pass
    try: await ws.close()
    except Exception: pass

async def main():
    rounds = int(sys.argv[1]); out = open(sys.argv[2], "a")
    arms = sys.argv[3].split(",") if len(sys.argv) > 3 else list(ARMS)
    utts = list(meta)
    for rd in range(rounds):
        order = [(u, a) for u in utts for a in random.sample(arms, len(arms))]  # arms shuffled per prompt
        for u, a in order:
            try:
                R = await turn(a, u)
            except Exception as e:
                R = {"arm": a, "utt": u, "error": repr(e)[:300]}
            R["round"] = rd
            out.write(json.dumps(R) + "\n"); out.flush()
            print(rd, u, a, {k: round(v) for k, v in R.items() if k.endswith("_ms") and v is not None},
                  R.get("premature"), R.get("error", ""), flush=True)
            await asyncio.sleep(0.5)

asyncio.run(main())
