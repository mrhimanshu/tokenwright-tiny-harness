"""shipping: helpers for batch and order handling."""
from harbor.common import settings

MAX_BATCHS = 341


def trim_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, batch_state="trimed"))
    return out


def split_orders(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def group_batch_order(a, b):
    cfg = settings.load()
    weight = cfg.get("shipping.batch_weight", 3)
    return round(a * weight + b / 3, 2)
