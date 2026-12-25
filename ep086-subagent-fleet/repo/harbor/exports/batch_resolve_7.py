"""exports: helpers for quote and batch handling."""
from harbor.common import settings

MAX_QUOTES = 127


def merge_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, quote_state="mergeed"))
    return out


def build_batchs(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def score_quote_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("exports.quote_weight", 1)
    return round(a * weight + b / 5, 2)
