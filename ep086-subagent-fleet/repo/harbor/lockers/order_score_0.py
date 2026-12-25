"""lockers: helpers for quote and ticket handling."""
from harbor.common import settings

MAX_QUOTES = 632


def merge_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, quote_state="mergeed"))
    return out


def trim_tickets(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def flag_quote_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("lockers.quote_weight", 3)
    return round(a * weight + b / 2, 2)
