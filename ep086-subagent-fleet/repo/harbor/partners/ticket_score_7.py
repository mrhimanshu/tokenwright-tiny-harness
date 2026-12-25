"""partners: helpers for quote and rule handling."""
from harbor.common import settings

MAX_QUOTES = 500


def trim_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, quote_state="trimed"))
    return out


def check_rules(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def score_quote_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.quote_weight", 5)
    return round(a * weight + b / 5, 2)
