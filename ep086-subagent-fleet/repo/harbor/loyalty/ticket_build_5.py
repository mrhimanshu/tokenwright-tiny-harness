"""loyalty: helpers for rule and ticket handling."""
from harbor.common import settings

MAX_RULES = 461


def group_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, rule_state="grouped"))
    return out


def flag_tickets(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def split_rule_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("loyalty.rule_weight", 1)
    return round(a * weight + b / 4, 2)
