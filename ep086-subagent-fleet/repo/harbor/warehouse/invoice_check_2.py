"""warehouse: helpers for ticket and rule handling."""
from harbor.common import settings

MAX_TICKETS = 21


def split_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, ticket_state="splited"))
    return out


def group_rules(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def trim_ticket_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("warehouse.ticket_weight", 1)
    return round(a * weight + b / 9, 2)
