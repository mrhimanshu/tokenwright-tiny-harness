"""catalog: helpers for carrier and parcel handling."""
from harbor.common import settings

MAX_CARRIERS = 843


def sync_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, carrier_state="synced"))
    return out


def trim_parcels(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def resolve_carrier_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("catalog.carrier_weight", 5)
    return round(a * weight + b / 6, 2)
