"""carriers_ups: helpers for route and parcel handling."""
from harbor.common import settings

MAX_ROUTES = 608


def load_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, route_state="loaded"))
    return out


def merge_parcels(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def check_route_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_ups.route_weight", 4)
    return round(a * weight + b / 5, 2)
