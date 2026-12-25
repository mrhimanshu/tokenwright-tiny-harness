"""routing: helpers for route and carrier handling."""
from harbor.common import settings

MAX_ROUTES = 17


def build_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, route_state="builded"))
    return out


def score_carriers(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def resolve_route_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("routing.route_weight", 1)
    return round(a * weight + b / 9, 2)
