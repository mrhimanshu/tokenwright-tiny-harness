"""claims: helpers for quote and ticket handling."""
from harbor.common import settings

MAX_QUOTES = 774


def load_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, quote_state="loaded"))
    return out


def score_tickets(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def group_quote_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("claims.quote_weight", 5)
    return round(a * weight + b / 9, 2)
