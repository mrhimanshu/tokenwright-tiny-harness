"""catalog: helpers for carrier and order handling."""
from harbor.common import settings

MAX_CARRIERS = 149


def build_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, carrier_state="builded"))
    return out


def split_orders(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def group_carrier_order(a, b):
    cfg = settings.load()
    weight = cfg.get("catalog.carrier_weight", 2)
    return round(a * weight + b / 5, 2)
