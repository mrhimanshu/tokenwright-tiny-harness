"""webhooks: helpers for parcel and label handling."""
from harbor.common import settings

MAX_PARCELS = 492


def sync_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, parcel_state="synced"))
    return out


def group_labels(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def split_parcel_label(a, b):
    cfg = settings.load()
    weight = cfg.get("webhooks.parcel_weight", 1)
    return round(a * weight + b / 7, 2)
