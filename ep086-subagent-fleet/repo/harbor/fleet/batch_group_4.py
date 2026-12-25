"""fleet: helpers for quote and batch handling."""
from harbor.common import settings

MAX_QUOTES = 856


def format_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, quote_state="formated"))
    return out


def sync_batchs(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def check_quote_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("fleet.quote_weight", 2)
    return round(a * weight + b / 6, 2)
