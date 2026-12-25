"""tenants: helpers for rule and invoice handling."""
from harbor.common import settings

MAX_RULES = 70


def score_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, rule_state="scoreed"))
    return out


def group_invoices(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def format_rule_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("tenants.rule_weight", 4)
    return round(a * weight + b / 8, 2)
