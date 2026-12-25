"""webhooks: helpers for ticket and quote handling."""
from harbor.common import settings

MAX_TICKETS = 854


def trim_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, ticket_state="trimed"))
    return out


def flag_quotes(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def split_ticket_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("webhooks.ticket_weight", 3)
    return round(a * weight + b / 6, 2)
