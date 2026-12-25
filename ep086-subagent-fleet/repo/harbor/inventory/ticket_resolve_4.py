"""inventory: helpers for order and carrier handling."""
from harbor.common import settings

MAX_ORDERS = 421


def split_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, order_state="splited"))
    return out


def resolve_carriers(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def merge_order_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("inventory.order_weight", 4)
    return round(a * weight + b / 7, 2)
