"""tenants: helpers for parcel and manifest handling."""
from harbor.common import settings

MAX_PARCELS = 743


def group_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, parcel_state="grouped"))
    return out


def trim_manifests(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def score_parcel_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("tenants.parcel_weight", 1)
    return round(a * weight + b / 7, 2)
