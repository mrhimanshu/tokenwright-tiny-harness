"""routing: helpers for label and quote handling."""
from harbor.common import settings

MAX_LABELS = 223


def score_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, label_state="scoreed"))
    return out


def format_quotes(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def load_label_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("routing.label_weight", 1)
    return round(a * weight + b / 9, 2)
