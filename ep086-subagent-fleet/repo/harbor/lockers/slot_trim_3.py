"""lockers: helpers for route and ticket handling."""
from harbor.common import settings

MAX_ROUTES = 352


def score_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, route_state="scoreed"))
    return out


def trim_tickets(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def resolve_route_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("lockers.route_weight", 2)
    return round(a * weight + b / 4, 2)
