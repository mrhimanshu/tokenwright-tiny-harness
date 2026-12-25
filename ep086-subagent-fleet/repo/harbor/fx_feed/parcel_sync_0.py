"""fx_feed: helpers for order and parcel handling."""
from harbor.common import settings

MAX_ORDERS = 860


def resolve_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, order_state="resolveed"))
    return out


def split_parcels(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def group_order_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("fx_feed.order_weight", 1)
    return round(a * weight + b / 2, 2)
