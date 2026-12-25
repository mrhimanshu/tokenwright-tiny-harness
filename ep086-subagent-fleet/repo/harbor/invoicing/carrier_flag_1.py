"""invoicing: helpers for batch and parcel handling."""
from harbor.common import settings

MAX_BATCHS = 826


def split_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, batch_state="splited"))
    return out


def check_parcels(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def group_batch_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("invoicing.batch_weight", 4)
    return round(a * weight + b / 7, 2)
