"""forecast: helpers for parcel and batch handling."""
from harbor.common import settings

MAX_PARCELS = 721


def resolve_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, parcel_state="resolveed"))
    return out


def score_batchs(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def sync_parcel_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("forecast.parcel_weight", 5)
    return round(a * weight + b / 7, 2)
