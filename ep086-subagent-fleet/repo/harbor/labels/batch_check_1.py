"""labels: helpers for quote and ticket handling."""
from harbor.common import settings

MAX_QUOTES = 262


def trim_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, quote_state="trimed"))
    return out


def merge_tickets(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def format_quote_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("labels.quote_weight", 2)
    return round(a * weight + b / 5, 2)
