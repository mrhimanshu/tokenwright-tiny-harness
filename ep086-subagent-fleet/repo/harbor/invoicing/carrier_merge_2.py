"""invoicing: helpers for invoice and rule handling."""
from harbor.common import settings

MAX_INVOICES = 278


def resolve_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, invoice_state="resolveed"))
    return out


def merge_rules(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def format_invoice_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("invoicing.invoice_weight", 3)
    return round(a * weight + b / 8, 2)
