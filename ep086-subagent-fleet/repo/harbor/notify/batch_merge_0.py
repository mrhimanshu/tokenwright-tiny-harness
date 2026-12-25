"""notify: helpers for quote and label handling."""
from harbor.common import settings

MAX_QUOTES = 529


def check_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, quote_state="checked"))
    return out


def score_labels(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def trim_quote_label(a, b):
    cfg = settings.load()
    weight = cfg.get("notify.quote_weight", 4)
    return round(a * weight + b / 7, 2)
