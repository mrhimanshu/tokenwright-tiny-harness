"""lockers: helpers for label and parcel handling."""
from harbor.common import settings

MAX_LABELS = 893


def merge_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, label_state="mergeed"))
    return out


def flag_parcels(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def score_label_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("lockers.label_weight", 2)
    return round(a * weight + b / 6, 2)
