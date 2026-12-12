"""CodeAudio (Qwen-SVG AudioSVG, profile mdct-r16000-h1024-q9-legacybg) in Python.

decode(): a line-by-line port of the JavaScript decoder embedded in Qwen's own sample SVGs
(readAudioParameters + renderAudio, same xorshift noise seed, same validation rules).
encode(): our own encoder (Qwen did not release theirs): MDCT with the same sine window/kernel,
per-frame integer gain, q in -9..9 with amplitude = sign(q)*scale*(|q|/9)^2, bins below |q|<QMIN dropped,
11 noise bands describing the energy of the dropped bins.
"""
import math, re, xml.etree.ElementTree as ET
import numpy as np

NS = "urn:audio-mdct"
HOPS = {128, 192, 256, 384, 512, 576, 768, 1024, 1152, 1536}
BAND_HZ = [0, 150, 300, 500, 800, 1200, 1800, 2500, 3500, 4700, 6200]


class CodeAudioError(ValueError):
    pass


def _int(v, lo, hi):
    if v is None or not re.fullmatch(r"-?(?:0|[1-9]\d*)", v):
        raise CodeAudioError(f"integer parameter invalid: {v!r}")
    n = int(v)
    if n < lo or n > hi:
        raise CodeAudioError(f"integer parameter out of range: {v}")
    return n


def _tag(el):
    return el.tag.split("}")[-1], (el.tag[1:].split("}")[0] if el.tag.startswith("{") else None)


def find_track(svg_text):
    if len(svg_text) > 2_000_000:
        raise CodeAudioError("too large")
    try:
        root = ET.fromstring(svg_text.encode("utf-8"))
    except ET.ParseError as e:
        raise CodeAudioError(f"Malformed SVG: {e}")
    tracks = [e for e in root.iter() if e.tag == f"{{{NS}}}audio"]
    if len(tracks) != 1:
        raise CodeAudioError("Expected a single AudioSVG track")
    return tracks[0]


def read_params(svg_text):
    tr = find_track(svg_text)
    rate = _int(tr.get("rate"), 16000, 24000)
    length = _int(tr.get("samples"), 1, 1_440_000)
    seconds = tr.get("duration") or ""
    profile = tr.get("profile") or ""
    m = re.fullmatch(r"mdct-r(?:16000|24000)-h(\d+)-q9-legacybg", profile)
    hop = int(m.group(1)) if m else -1
    try:
        noise_gain = float(tr.get("noiseGain"))
        peak_limit = float(tr.get("peak"))
    except (TypeError, ValueError):
        raise CodeAudioError("Unsupported AudioSVG profile")
    if (rate not in (16000, 24000) or hop not in HOPS or not profile.startswith(f"mdct-r{rate}-")
            or not re.fullmatch(r"(?:0|[1-9]\d*)(?:\.\d+)?s", seconds)
            or abs(float(seconds[:-1]) * rate - length) > 0.002
            or not (0 <= noise_gain <= 2) or peak_limit not in (0, 0.99)):
        raise CodeAudioError("Unsupported AudioSVG profile")
    fc = math.ceil(length / hop) + 1
    bins = np.zeros((fc, hop), np.int32)
    gains = np.zeros(fc, np.int32)
    kids = list(tr)
    if len(kids) != 2 or kids[0].tag != f"{{{NS}}}g" or kids[0].get("id") != "mdct-main" \
            or kids[1].tag != f"{{{NS}}}g" or kids[1].get("id") != "stochastic-background":
        raise CodeAudioError("Invalid AudioSVG layers")
    main, bg = kids

    def frame(v):
        if not re.fullmatch(r"(?:0|[1-9]\d*)(?:\.\d{1,7})?s", v or ""):
            raise CodeAudioError(f"Invalid timestamp {v!r}")
        whole, _, frac = v[:-1].partition(".")
        div = 10 ** len(frac)
        num = (int(whole) * div + int(frac or "0")) * rate
        step = div * hop
        if num % step or num // step >= fc:
            raise CodeAudioError(f"timestamp outside hop grid {v}")
        return num // step

    prior_start, prior_frame = -1, -1
    edges_b = [hop // 16, hop // 4, hop // 2, hop]
    for seg in main:
        start = frame(seg.get("at"))
        base = _int(seg.get("gainDb"), -200, 60)
        if seg.tag != f"{{{NS}}}g" or start % 16 or start <= prior_start:
            raise CodeAudioError("Invalid AudioSVG segment")
        prior_start = start
        for row in seg:
            t = frame(row.get("at"))
            g = base + _int(row.get("gainOffsetDb"), -260, 260)
            if row.tag != f"{{{NS}}}cosine" or t < start or t >= start + 16 or t <= prior_frame or g < -200 or g > 60:
                raise CodeAudioError("Invalid AudioSVG cosine row")
            prior_frame = t
            gains[t] = g
            nxt = 0
            b = row.get("bins") or ""
            for chunk in b.split(" "):
                if not re.fullmatch(r"\d+:-?\d+(?:,-?\d+)*", chunk):
                    raise CodeAudioError(f"Invalid bin run {chunk!r}")
                idx, enc = chunk.split(":")
                first = _int(idx, nxt, hop - 1)
                vals = enc.split(",")
                nxt = first + len(vals)
                if len(vals) > 16 or nxt > next(e for e in edges_b if e > first):
                    raise CodeAudioError("Invalid bin span")
                for o, v in enumerate(vals):
                    bins[t, first + o] = _int(v, -9, 9)
    edges = [max(0, min(hop, math.ceil(hz * 2 * hop / rate - 0.5))) for hz in BAND_HZ + [rate / 2]]
    bands = list(bg)
    if len(bands) != len(edges) - 1:
        raise CodeAudioError("band count differs")
    noise = []
    for i, band in enumerate(bands):
        if band.tag != f"{{{NS}}}band" or _int(band.get("lo"), 0, hop) != edges[i] or _int(band.get("hi"), 0, hop) != edges[i + 1]:
            raise CodeAudioError("Invalid band")
        knots = []
        for pair in (band.get("knots") or "").split(" "):
            p = pair.split(":")
            if len(p) != 2:
                raise CodeAudioError("Invalid band knot")
            knots.append((frame(p[0]), _int(p[1], -120, 10)))
        if knots[0][0] != 0 or knots[-1][0] != fc - 1 or any(knots[i][0] <= knots[i - 1][0] for i in range(1, len(knots))):
            raise CodeAudioError("band knots do not span the track")
        arr = np.zeros(fc)
        k = 0
        for t in range(fc):
            while k < len(knots) - 2 and t > knots[k + 1][0]:
                k += 1
            (s0, lo), (s1, hi) = knots[k], knots[k + 1]
            arr[t] = lo + (hi - lo) * (t - s0) / (s1 - s0)
        noise.append(arr)
    return dict(rate=rate, length=length, hop=hop, fc=fc, bins=bins, gains=gains, edges=edges,
                noise=noise, noise_gain=noise_gain, peak_limit=peak_limit)


def basis(hop):
    w = 2 * hop
    j = np.arange(w)
    win = np.sin(np.pi * (j + 0.5) / w)
    k = np.arange(hop)[:, None]
    return win[None, :] * np.cos(np.pi * (k + 0.5) / hop * (j[None, :] + 0.5 + hop / 2))  # (hop, 2hop)


def render(p):
    hop, fc, length = p["hop"], p["fc"], p["length"]
    B = basis(hop)
    mix = np.zeros(length + 3 * hop, np.float64)
    seed = 73421
    M = 0xFFFFFFFF
    for t in range(fc):
        scale = 10 ** (p["gains"][t] / 20)
        q = p["bins"][t].astype(np.float64)
        amp = np.sign(q) * scale * (np.abs(q) / 9) ** 2
        for b in range(len(p["noise"])):
            g = p["noise"][b][t]
            a = 0.0 if g <= -100 else p["noise_gain"] * 10 ** (g / 20) * math.sqrt(3)
            for k in range(p["edges"][b], p["edges"][b + 1]):
                if p["bins"][t, k]:
                    continue
                # JS: seed ^= seed << 13 (32-bit signed), seed ^= seed >>> 17, seed ^= seed << 5
                seed = (seed ^ (seed << 13)) & M
                seed = (seed ^ (seed >> 17)) & M
                seed = (seed ^ (seed << 5)) & M
                amp[k] = a * (seed / 2147483648 - 1)
        nz = np.nonzero(amp)[0]
        if len(nz):
            mix[t * hop: t * hop + 2 * hop] += amp[nz] @ B[nz]
    s = mix[hop: hop + length]
    peak = np.max(np.abs(s)) if length else 0
    if p["peak_limit"] and peak > p["peak_limit"]:
        s = s * (p["peak_limit"] / peak)
    return s.astype(np.float32), p["rate"]


def decode(svg_text):
    return render(read_params(svg_text))


def mdct_frames(x, hop):
    """Forward MDCT matching the decoder's kernel (TDAC, sine window). Frame t covers padded x[t*hop : t*hop+2hop]."""
    length = len(x)
    fc = math.ceil(length / hop) + 1
    pad = np.zeros((fc + 1) * hop + hop)
    pad[hop: hop + length] = x
    B = basis(hop)
    X = np.empty((fc, hop))
    for t in range(fc):
        X[t] = (2.0 / hop) * (B @ pad[t * hop: t * hop + 2 * hop])
    return X


def _ts(frame, hop, rate):
    s = frame * hop / rate
    txt = f"{s:.7f}".rstrip("0").rstrip(".")
    return (txt if "." in txt or txt else "0") + "s"


def encode(x, rate=16000, hop=1024, qmin=3, max_bins=None, noise_gain=0.5, lang="und"):
    x = np.asarray(x, np.float64)
    length = len(x)
    X = mdct_frames(x, hop)
    fc = X.shape[0]
    edges_b = [hop // 16, hop // 4, hop // 2, hop]
    rows = {}
    resid = np.array(X)
    for t in range(fc):
        m = np.max(np.abs(X[t]))
        if m < 1e-6:
            continue
        g = math.ceil(20 * math.log10(m))
        g = max(-200, min(60, g))
        scale = 10 ** (g / 20)
        q = np.sign(X[t]) * np.round(9 * np.sqrt(np.abs(X[t]) / scale))
        q = np.clip(q, -9, 9).astype(int)
        q[np.abs(q) < qmin] = 0
        if max_bins:
            keep = np.argsort(-np.abs(X[t]))[:max_bins]
            mask = np.zeros(hop, bool); mask[keep] = True
            q[~mask] = 0
        if not q.any():
            continue
        resid[t][q != 0] = 0
        rows[t] = (g, q)
    # noise bands from residual RMS of dropped bins
    edges = [max(0, min(hop, math.ceil(hz * 2 * hop / rate - 0.5))) for hz in BAND_HZ + [rate / 2]]
    band_db = np.full((len(edges) - 1, fc), -120.0)
    for b in range(len(edges) - 1):
        seg = resid[:, edges[b]:edges[b + 1]]
        rms = np.sqrt(np.mean(seg ** 2, axis=1)) / noise_gain
        with np.errstate(divide="ignore"):
            band_db[b] = np.clip(np.round(20 * np.log10(np.maximum(rms, 1e-9))), -120, 10)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 160"><g id="audio-sound" data-language="{lang}"><metadata>',
           f'<audio xmlns="{NS}" profile="mdct-r{rate}-h{hop}-q9-legacybg" rate="{rate}" samples="{length}" '
           f'duration="{_ts_dur(length, rate)}" noiseGain="{noise_gain}" peak="0.99"><g id="mdct-main">']
    for s0 in range(0, fc, 16):
        ts = [t for t in range(s0, min(fc, s0 + 16)) if t in rows]
        if not ts:
            continue
        base = max(rows[t][0] for t in ts)
        out.append(f'<g at="{_ts(s0, hop, rate)}" gainDb="{base}">')
        for t in ts:
            g, q = rows[t]
            runs = []
            k = 0
            while k < hop:
                if q[k] == 0:
                    k += 1; continue
                edge = next(e for e in edges_b if e > k)
                vals = []
                j = k
                while j < edge and len(vals) < 16:
                    if q[j] != 0:
                        vals.append(int(q[j])); j += 1
                    elif j + 1 < edge and q[j + 1] != 0 and len(vals) < 15:
                        vals.append(0); j += 1
                    else:
                        break
                runs.append(f"{k}:" + ",".join(map(str, vals)))
                k = j
            out.append(f'<cosine at="{_ts(t, hop, rate)}" gainOffsetDb="{g - base}" bins="{" ".join(runs)}"/>')
        out.append("</g>")
    out.append('</g><g id="stochastic-background">')
    for b in range(len(edges) - 1):
        knots = []
        step = 4
        fr = list(range(0, fc, step))
        if fr[-1] != fc - 1:
            fr.append(fc - 1)
        for t in fr:
            lo_t, hi_t = max(0, t - step // 2), min(fc, t + step // 2 + 1)
            knots.append(f"{_ts(t, hop, rate)}:{int(round(np.mean(band_db[b, lo_t:hi_t])))}")
        out.append(f'<band lo="{edges[b]}" hi="{edges[b + 1]}" knots="{" ".join(knots)}"/>')
    out.append("</g></audio></metadata></g></svg>")
    return "\n".join(out)


def _ts_dur(length, rate):
    s = f"{length / rate:.7f}".rstrip("0").rstrip(".")
    return s + "s"


def read_wav16k(path):
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def write_wav(path, s, rate=16000):
    import wave
    s16 = np.clip(np.asarray(s) * 32767, -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(s16.tobytes())
