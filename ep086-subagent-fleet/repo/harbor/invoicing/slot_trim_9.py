"""invoicing: helpers for slot and order handling."""
from harbor.common import settings

MAX_SLOTS = 354


def check_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, slot_state="checked"))
    return out


def group_orders(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def build_slot_order(a, b):
    cfg = settings.load()
    weight = cfg.get("invoicing.slot_weight", 4)
    return round(a * weight + b / 3, 2)
