"""scheduler: helpers for label and ticket handling."""
from harbor.common import settings

MAX_LABELS = 717


def check_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, label_state="checked"))
    return out


def format_tickets(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def resolve_label_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.label_weight", 4)
    return round(a * weight + b / 9, 2)
