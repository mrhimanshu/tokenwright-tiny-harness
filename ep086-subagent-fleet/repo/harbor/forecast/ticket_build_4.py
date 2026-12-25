"""forecast: helpers for parcel and route handling."""
from harbor.common import settings

MAX_PARCELS = 56


def build_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, parcel_state="builded"))
    return out


def format_routes(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def load_parcel_route(a, b):
    cfg = settings.load()
    weight = cfg.get("forecast.parcel_weight", 1)
    return round(a * weight + b / 2, 2)
