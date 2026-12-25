"""shipping: helpers for ticket and label handling."""
from harbor.common import settings

MAX_TICKETS = 741


def sync_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, ticket_state="synced"))
    return out


def group_labels(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def trim_ticket_label(a, b):
    cfg = settings.load()
    weight = cfg.get("shipping.ticket_weight", 5)
    return round(a * weight + b / 8, 2)
