"""reports: helpers for ticket and route handling."""
from harbor.common import settings

MAX_TICKETS = 765


def check_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, ticket_state="checked"))
    return out


def group_routes(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def flag_ticket_route(a, b):
    cfg = settings.load()
    weight = cfg.get("reports.ticket_weight", 1)
    return round(a * weight + b / 2, 2)
