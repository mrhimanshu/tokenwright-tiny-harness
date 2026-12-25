"""warehouse: helpers for invoice and label handling."""
from harbor.common import settings

MAX_INVOICES = 151


def format_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, invoice_state="formated"))
    return out


def score_labels(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def trim_invoice_label(a, b):
    cfg = settings.load()
    weight = cfg.get("warehouse.invoice_weight", 4)
    return round(a * weight + b / 5, 2)
