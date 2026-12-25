"""routing: helpers for ticket and quote handling."""
from harbor.common import settings

MAX_TICKETS = 206


def score_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, ticket_state="scoreed"))
    return out


def format_quotes(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def flag_ticket_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("routing.ticket_weight", 4)
    return round(a * weight + b / 9, 2)
