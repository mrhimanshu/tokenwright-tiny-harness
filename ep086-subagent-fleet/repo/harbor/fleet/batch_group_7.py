"""fleet: helpers for carrier and batch handling."""
from harbor.common import settings

MAX_CARRIERS = 553


def resolve_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, carrier_state="resolveed"))
    return out


def sync_batchs(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def group_carrier_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("fleet.carrier_weight", 1)
    return round(a * weight + b / 7, 2)
