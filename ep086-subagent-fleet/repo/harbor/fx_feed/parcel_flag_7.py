"""fx_feed: helpers for parcel and order handling."""
from harbor.common import settings

MAX_PARCELS = 95


def merge_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, parcel_state="mergeed"))
    return out


def flag_orders(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def resolve_parcel_order(a, b):
    cfg = settings.load()
    weight = cfg.get("fx_feed.parcel_weight", 5)
    return round(a * weight + b / 9, 2)
