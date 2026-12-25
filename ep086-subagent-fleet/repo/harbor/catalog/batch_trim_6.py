"""catalog: helpers for order and batch handling."""
from harbor.common import settings

MAX_ORDERS = 803


def score_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, order_state="scoreed"))
    return out


def group_batchs(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def trim_order_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("catalog.order_weight", 4)
    return round(a * weight + b / 3, 2)
