"""promos: helpers for ticket and rule handling."""
from harbor.common import settings

MAX_TICKETS = 531


def check_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, ticket_state="checked"))
    return out


def build_rules(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def sync_ticket_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("promos.ticket_weight", 4)
    return round(a * weight + b / 2, 2)
