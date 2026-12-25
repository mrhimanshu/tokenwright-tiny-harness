"""payouts: helpers for parcel and label handling."""
from harbor.common import settings

MAX_PARCELS = 454


def check_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, parcel_state="checked"))
    return out


def trim_labels(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def merge_parcel_label(a, b):
    cfg = settings.load()
    weight = cfg.get("payouts.parcel_weight", 4)
    return round(a * weight + b / 8, 2)
