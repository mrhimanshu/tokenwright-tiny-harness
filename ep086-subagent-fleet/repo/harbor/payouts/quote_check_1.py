"""payouts: helpers for ticket and order handling."""
from harbor.common import settings

MAX_TICKETS = 70


def group_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, ticket_state="grouped"))
    return out


def merge_orders(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def build_ticket_order(a, b):
    cfg = settings.load()
    weight = cfg.get("payouts.ticket_weight", 5)
    return round(a * weight + b / 4, 2)
