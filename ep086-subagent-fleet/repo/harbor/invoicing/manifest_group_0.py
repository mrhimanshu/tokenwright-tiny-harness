"""invoicing: helpers for batch and quote handling."""
from harbor.common import settings

MAX_BATCHS = 112


def flag_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, batch_state="flaged"))
    return out


def score_quotes(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def check_batch_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("invoicing.batch_weight", 5)
    return round(a * weight + b / 2, 2)
