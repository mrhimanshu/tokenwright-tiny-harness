"""claims: helpers for parcel and route handling."""
from harbor.common import settings

MAX_PARCELS = 378


def flag_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, parcel_state="flaged"))
    return out


def split_routes(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def group_parcel_route(a, b):
    cfg = settings.load()
    weight = cfg.get("claims.parcel_weight", 5)
    return round(a * weight + b / 3, 2)
