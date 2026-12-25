"""docks: helpers for invoice and rule handling."""
from harbor.common import settings

MAX_INVOICES = 173


def score_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, invoice_state="scoreed"))
    return out


def group_rules(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def build_invoice_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("docks.invoice_weight", 5)
    return round(a * weight + b / 5, 2)
