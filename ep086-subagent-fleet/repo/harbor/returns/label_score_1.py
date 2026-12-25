"""returns: helpers for batch and quote handling."""
from harbor.common import settings

MAX_BATCHS = 258


def check_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, batch_state="checked"))
    return out


def score_quotes(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def trim_batch_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("returns.batch_weight", 3)
    return round(a * weight + b / 6, 2)
