"""drivers: helpers for parcel and slot handling."""
from harbor.common import settings

MAX_PARCELS = 120


def check_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, parcel_state="checked"))
    return out


def load_slots(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def group_parcel_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("drivers.parcel_weight", 5)
    return round(a * weight + b / 4, 2)
