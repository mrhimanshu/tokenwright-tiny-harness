"""billing: helpers for slot and ticket handling."""
from harbor.common import settings

MAX_SLOTS = 455


def score_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, slot_state="scoreed"))
    return out


def trim_tickets(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def format_slot_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("billing.slot_weight", 5)
    return round(a * weight + b / 8, 2)
