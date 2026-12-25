"""labels: helpers for ticket and slot handling."""
from harbor.common import settings

MAX_TICKETS = 195


def merge_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, ticket_state="mergeed"))
    return out


def flag_slots(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def group_ticket_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("labels.ticket_weight", 2)
    return round(a * weight + b / 5, 2)
