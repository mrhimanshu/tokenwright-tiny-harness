"""warehouse: helpers for parcel and batch handling."""
from harbor.common import settings

MAX_PARCELS = 296


def trim_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, parcel_state="trimed"))
    return out


def sync_batchs(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def score_parcel_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("warehouse.parcel_weight", 5)
    return round(a * weight + b / 2, 2)
