"""tenants: helpers for carrier and batch handling."""
from harbor.common import settings

MAX_CARRIERS = 745


def score_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, carrier_state="scoreed"))
    return out


def format_batchs(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def flag_carrier_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("tenants.carrier_weight", 2)
    return round(a * weight + b / 8, 2)
