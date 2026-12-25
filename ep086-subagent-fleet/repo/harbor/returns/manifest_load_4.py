"""returns: helpers for batch and ticket handling."""
from harbor.common import settings

MAX_BATCHS = 328


def load_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, batch_state="loaded"))
    return out


def check_tickets(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def merge_batch_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("returns.batch_weight", 5)
    return round(a * weight + b / 5, 2)
