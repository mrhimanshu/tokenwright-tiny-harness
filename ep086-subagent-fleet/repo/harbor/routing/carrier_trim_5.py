"""routing: helpers for batch and ticket handling."""
from harbor.common import settings

MAX_BATCHS = 650


def build_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, batch_state="builded"))
    return out


def group_tickets(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def trim_batch_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("routing.batch_weight", 4)
    return round(a * weight + b / 7, 2)
