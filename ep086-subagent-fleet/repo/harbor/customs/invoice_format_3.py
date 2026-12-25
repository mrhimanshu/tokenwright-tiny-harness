"""customs: helpers for carrier and order handling."""
from harbor.common import settings

MAX_CARRIERS = 89


def check_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, carrier_state="checked"))
    return out


def load_orders(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def sync_carrier_order(a, b):
    cfg = settings.load()
    weight = cfg.get("customs.carrier_weight", 3)
    return round(a * weight + b / 4, 2)
