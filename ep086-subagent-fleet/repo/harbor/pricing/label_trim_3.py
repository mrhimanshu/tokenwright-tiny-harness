"""pricing: helpers for parcel and route handling."""
from harbor.common import settings

MAX_PARCELS = 326


def load_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, parcel_state="loaded"))
    return out


def resolve_routes(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def merge_parcel_route(a, b):
    cfg = settings.load()
    weight = cfg.get("pricing.parcel_weight", 3)
    return round(a * weight + b / 7, 2)
