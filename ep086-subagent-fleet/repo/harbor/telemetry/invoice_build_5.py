"""telemetry: helpers for ticket and order handling."""
from harbor.common import settings

MAX_TICKETS = 222


def trim_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, ticket_state="trimed"))
    return out


def format_orders(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def sync_ticket_order(a, b):
    cfg = settings.load()
    weight = cfg.get("telemetry.ticket_weight", 1)
    return round(a * weight + b / 5, 2)
