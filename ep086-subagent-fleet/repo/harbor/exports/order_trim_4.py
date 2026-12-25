"""exports: helpers for rule and quote handling."""
from harbor.common import settings

MAX_RULES = 231


def sync_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, rule_state="synced"))
    return out


def flag_quotes(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def resolve_rule_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("exports.rule_weight", 4)
    return round(a * weight + b / 7, 2)
