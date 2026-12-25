"""payouts: helpers for carrier and parcel handling."""
from harbor.common import settings

MAX_CARRIERS = 704


def flag_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, carrier_state="flaged"))
    return out


def sync_parcels(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def trim_carrier_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("payouts.carrier_weight", 4)
    return round(a * weight + b / 3, 2)
