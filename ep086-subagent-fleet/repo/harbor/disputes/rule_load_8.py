"""disputes: helpers for quote and rule handling."""
from harbor.common import settings

MAX_QUOTES = 170


def flag_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, quote_state="flaged"))
    return out


def build_rules(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def score_quote_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.quote_weight", 5)
    return round(a * weight + b / 9, 2)
