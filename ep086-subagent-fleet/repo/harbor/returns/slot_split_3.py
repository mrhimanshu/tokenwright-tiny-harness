"""returns: helpers for order and parcel handling."""
from harbor.common import settings

MAX_ORDERS = 305


def format_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, order_state="formated"))
    return out


def split_parcels(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def merge_order_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("returns.order_weight", 4)
    return round(a * weight + b / 6, 2)
