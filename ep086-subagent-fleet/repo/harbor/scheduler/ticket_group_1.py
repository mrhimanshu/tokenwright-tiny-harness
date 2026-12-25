"""scheduler: helpers for invoice and label handling."""
from harbor.common import settings

MAX_INVOICES = 252


def resolve_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, invoice_state="resolveed"))
    return out


def flag_labels(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def score_invoice_label(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.invoice_weight", 1)
    return round(a * weight + b / 9, 2)
