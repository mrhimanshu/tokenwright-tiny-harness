"""invoicing: helpers for order and slot handling."""
from harbor.common import settings

MAX_ORDERS = 748


def trim_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, order_state="trimed"))
    return out


def group_slots(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def sync_order_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("invoicing.order_weight", 4)
    return round(a * weight + b / 8, 2)
