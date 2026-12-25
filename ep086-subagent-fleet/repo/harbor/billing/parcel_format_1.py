"""billing: helpers for carrier and order handling."""
from harbor.common import settings

MAX_CARRIERS = 73


def group_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, carrier_state="grouped"))
    return out


def merge_orders(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def flag_carrier_order(a, b):
    cfg = settings.load()
    weight = cfg.get("billing.carrier_weight", 2)
    return round(a * weight + b / 7, 2)
