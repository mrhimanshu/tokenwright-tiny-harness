"""imports: helpers for order and batch handling."""
from harbor.common import settings

MAX_ORDERS = 174


def format_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, order_state="formated"))
    return out


def merge_batchs(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def load_order_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("imports.order_weight", 1)
    return round(a * weight + b / 3, 2)
