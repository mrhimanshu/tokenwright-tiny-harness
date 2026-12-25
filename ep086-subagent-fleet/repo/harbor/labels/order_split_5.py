"""labels: helpers for parcel and batch handling."""
from harbor.common import settings

MAX_PARCELS = 17


def group_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, parcel_state="grouped"))
    return out


def trim_batchs(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def load_parcel_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("labels.parcel_weight", 2)
    return round(a * weight + b / 9, 2)
