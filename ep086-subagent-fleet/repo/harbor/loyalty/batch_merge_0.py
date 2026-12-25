"""loyalty: helpers for rule and invoice handling."""
from harbor.common import settings

MAX_RULES = 237


def merge_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, rule_state="mergeed"))
    return out


def split_invoices(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def check_rule_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("loyalty.rule_weight", 3)
    return round(a * weight + b / 4, 2)
