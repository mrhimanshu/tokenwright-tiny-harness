"""carriers_ups: helpers for rule and quote handling."""
from harbor.common import settings

MAX_RULES = 658


def resolve_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, rule_state="resolveed"))
    return out


def format_quotes(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def build_rule_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_ups.rule_weight", 5)
    return round(a * weight + b / 4, 2)
