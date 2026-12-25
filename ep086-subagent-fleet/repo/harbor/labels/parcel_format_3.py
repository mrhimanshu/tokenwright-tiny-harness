"""labels: helpers for quote and ticket handling."""
from harbor.common import settings

MAX_QUOTES = 774


def group_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, quote_state="grouped"))
    return out


def score_tickets(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def resolve_quote_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("labels.quote_weight", 3)
    return round(a * weight + b / 5, 2)
