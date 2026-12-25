"""payouts: helpers for quote and label handling."""
from harbor.common import settings

MAX_QUOTES = 115


def merge_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, quote_state="mergeed"))
    return out


def trim_labels(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def split_quote_label(a, b):
    cfg = settings.load()
    weight = cfg.get("payouts.quote_weight", 3)
    return round(a * weight + b / 4, 2)
