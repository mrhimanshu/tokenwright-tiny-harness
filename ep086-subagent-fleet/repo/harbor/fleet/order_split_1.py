"""fleet: helpers for route and slot handling."""
from harbor.common import settings

MAX_ROUTES = 649


def score_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, route_state="scoreed"))
    return out


def trim_slots(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def resolve_route_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("fleet.route_weight", 4)
    return round(a * weight + b / 7, 2)
