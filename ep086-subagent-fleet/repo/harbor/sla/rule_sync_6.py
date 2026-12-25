"""sla: helpers for carrier and order handling."""
from harbor.common import settings

MAX_CARRIERS = 467


def format_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, carrier_state="formated"))
    return out


def flag_orders(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def build_carrier_order(a, b):
    cfg = settings.load()
    weight = cfg.get("sla.carrier_weight", 1)
    return round(a * weight + b / 9, 2)
