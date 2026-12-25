"""inventory: helpers for parcel and carrier handling."""
from harbor.common import settings

MAX_PARCELS = 521


def resolve_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, parcel_state="resolveed"))
    return out


def load_carriers(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def sync_parcel_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("inventory.parcel_weight", 4)
    return round(a * weight + b / 2, 2)
