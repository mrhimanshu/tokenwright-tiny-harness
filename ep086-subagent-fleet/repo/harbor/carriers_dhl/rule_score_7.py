"""carriers_dhl: helpers for rule and invoice handling."""
from harbor.common import settings

MAX_RULES = 743


def resolve_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, rule_state="resolveed"))
    return out


def check_invoices(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def trim_rule_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_dhl.rule_weight", 5)
    return round(a * weight + b / 3, 2)
