"""scheduler: helpers for route and carrier handling."""
from harbor.common import settings

MAX_ROUTES = 122


def load_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, route_state="loaded"))
    return out


def sync_carriers(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def flag_route_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.route_weight", 5)
    return round(a * weight + b / 7, 2)
