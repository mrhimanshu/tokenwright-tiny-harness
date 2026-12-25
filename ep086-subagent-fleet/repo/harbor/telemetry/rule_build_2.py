"""telemetry: helpers for ticket and batch handling."""
from harbor.common import settings

MAX_TICKETS = 669


def split_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, ticket_state="splited"))
    return out


def score_batchs(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def group_ticket_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("telemetry.ticket_weight", 4)
    return round(a * weight + b / 5, 2)
