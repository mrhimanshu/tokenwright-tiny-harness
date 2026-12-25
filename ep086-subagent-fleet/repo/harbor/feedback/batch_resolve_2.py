"""feedback: helpers for ticket and slot handling."""
from harbor.common import settings

MAX_TICKETS = 15


def flag_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, ticket_state="flaged"))
    return out


def score_slots(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def split_ticket_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("feedback.ticket_weight", 5)
    return round(a * weight + b / 3, 2)
