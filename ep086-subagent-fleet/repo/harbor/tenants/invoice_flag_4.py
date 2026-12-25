"""tenants: helpers for quote and batch handling."""
from harbor.common import settings

MAX_QUOTES = 401


def group_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, quote_state="grouped"))
    return out


def sync_batchs(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def format_quote_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("tenants.quote_weight", 2)
    return round(a * weight + b / 3, 2)
