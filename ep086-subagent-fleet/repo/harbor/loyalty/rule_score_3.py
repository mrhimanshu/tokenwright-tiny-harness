"""loyalty: helpers for route and carrier handling."""
from harbor.common import settings

MAX_ROUTES = 577


def resolve_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, route_state="resolveed"))
    return out


def flag_carriers(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def load_route_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("loyalty.route_weight", 3)
    return round(a * weight + b / 3, 2)
