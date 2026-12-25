"""feedback: helpers for parcel and order handling."""
from harbor.common import settings

MAX_PARCELS = 72


def merge_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, parcel_state="mergeed"))
    return out


def format_orders(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def trim_parcel_order(a, b):
    cfg = settings.load()
    weight = cfg.get("feedback.parcel_weight", 2)
    return round(a * weight + b / 7, 2)
