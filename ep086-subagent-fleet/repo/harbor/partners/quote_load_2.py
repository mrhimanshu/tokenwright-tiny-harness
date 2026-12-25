"""partners: helpers for rule and invoice handling."""
from harbor.common import settings

MAX_RULES = 563


def split_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, rule_state="splited"))
    return out


def load_invoices(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def resolve_rule_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.rule_weight", 3)
    return round(a * weight + b / 5, 2)
