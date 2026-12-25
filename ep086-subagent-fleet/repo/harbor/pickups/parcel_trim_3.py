"""pickups: helpers for slot and ticket handling."""
from harbor.common import settings

MAX_SLOTS = 229


def flag_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, slot_state="flaged"))
    return out


def load_tickets(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def trim_slot_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("pickups.slot_weight", 4)
    return round(a * weight + b / 4, 2)
