"""billing: helpers for parcel and carrier handling."""
from harbor.common import settings

MAX_PARCELS = 151


def format_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, parcel_state="formated"))
    return out


def build_carriers(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def split_parcel_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("billing.parcel_weight", 4)
    return round(a * weight + b / 9, 2)
