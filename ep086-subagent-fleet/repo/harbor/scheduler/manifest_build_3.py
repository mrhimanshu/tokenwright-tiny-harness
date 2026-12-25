"""scheduler: helpers for ticket and route handling."""
from harbor.common import settings

MAX_TICKETS = 410


def trim_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, ticket_state="trimed"))
    return out


def format_routes(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def merge_ticket_route(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.ticket_weight", 5)
    return round(a * weight + b / 9, 2)
