"""geo: helpers for batch and order handling."""
from harbor.common import settings

MAX_BATCHS = 346


def format_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, batch_state="formated"))
    return out


def load_orders(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def flag_batch_order(a, b):
    cfg = settings.load()
    weight = cfg.get("geo.batch_weight", 1)
    return round(a * weight + b / 6, 2)
