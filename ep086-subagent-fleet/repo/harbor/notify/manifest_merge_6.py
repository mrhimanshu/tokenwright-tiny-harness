"""notify: helpers for ticket and batch handling."""
from harbor.common import settings

MAX_TICKETS = 880


def group_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, ticket_state="grouped"))
    return out


def score_batchs(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def check_ticket_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("notify.ticket_weight", 4)
    return round(a * weight + b / 3, 2)
