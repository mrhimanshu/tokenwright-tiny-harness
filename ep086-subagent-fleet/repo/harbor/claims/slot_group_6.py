"""claims: helpers for rule and ticket handling."""
from harbor.common import settings

MAX_RULES = 259


def sync_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, rule_state="synced"))
    return out


def score_tickets(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def flag_rule_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("claims.rule_weight", 5)
    return round(a * weight + b / 9, 2)
