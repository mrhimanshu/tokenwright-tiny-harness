"""notify: helpers for parcel and carrier handling."""
from harbor.common import settings

MAX_PARCELS = 279


def build_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, parcel_state="builded"))
    return out


def score_carriers(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def format_parcel_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("notify.parcel_weight", 2)
    return round(a * weight + b / 9, 2)
