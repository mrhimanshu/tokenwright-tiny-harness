"""Shared Anthropic client, cost meter and retrying call for the EP059 lab."""
import json, os, threading, time
import anthropic

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
PRICE = {"haiku": (0.10, 0.50, 0.01, 0.125), "sonnet": (2.0, 10.0, 0.10, 2.5), "opus": (4.0, 20.0, 0.20, 5.0)}  # in, out, cache read, cache write per M
LOCK = threading.Lock()
LANGS = {"en": "English", "de": "German", "hi": "Hindi", "te": "Telugu"}

def client():
    key = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
    return anthropic.Anthropic(api_key=key, max_retries=2)

def text_of(r): return "".join(getattr(b, "text", "") for b in r.content).strip()

class Meter:
    def __init__(s): s.u = {}
    def add(s, mkey, r):
        u = r.usage
        with LOCK:
            d = s.u.setdefault(mkey, dict(inp=0, out=0, cr=0, cw=0, calls=0))
            d["inp"] += u.input_tokens; d["out"] += u.output_tokens; d["calls"] += 1
            d["cr"] += getattr(u, "cache_read_input_tokens", 0) or 0; d["cw"] += getattr(u, "cache_creation_input_tokens", 0) or 0
    def cost(s, mkey=None):
        tot = 0.0
        for k, u in s.u.items():
            if mkey and k != mkey: continue
            p = PRICE[k]; tot += (u["inp"]*p[0] + u["out"]*p[1] + u["cr"]*p[2] + u["cw"]*p[3]) / 1e6
        return round(tot, 5)

def call(cl, meter, mkey, max_tokens=4000, **kw):
    for i in range(6):
        try:
            r = cl.messages.create(model=MODELS[mkey], max_tokens=max_tokens, **kw)
            meter.add(mkey, r); return r
        except anthropic.BadRequestError: raise
        except (anthropic.RateLimitError, anthropic.APIStatusError, anthropic.APIConnectionError):
            time.sleep(5 * (i + 1))
    raise RuntimeError("API failed 6 times")

def append_jsonl(path, obj):
    with LOCK:
        with open(path, "a") as f: f.write(json.dumps(obj, ensure_ascii=False) + "\n")

def read_jsonl(path):
    if not os.path.exists(path): return []
    return [json.loads(l) for l in open(path) if l.strip()]

def log_cost(tag, meter):
    append_jsonl(os.path.join(HERE, "costs.jsonl"), {"tag": tag, "t": time.strftime("%FT%TZ", time.gmtime()), "usage": meter.u, "usd": meter.cost()})
