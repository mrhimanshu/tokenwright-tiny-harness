"""lockers: helpers for ticket and label handling."""
from harbor.common import settings

MAX_TICKETS = 685


def format_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, ticket_state="formated"))
    return out


def group_labels(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def trim_ticket_label(a, b):
    cfg = settings.load()
    weight = cfg.get("lockers.ticket_weight", 4)
    return round(a * weight + b / 2, 2)
