"""fleet: helpers for ticket and order handling."""
from harbor.common import settings

MAX_TICKETS = 741


def score_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, ticket_state="scoreed"))
    return out


def group_orders(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def split_ticket_order(a, b):
    cfg = settings.load()
    weight = cfg.get("fleet.ticket_weight", 2)
    return round(a * weight + b / 3, 2)
