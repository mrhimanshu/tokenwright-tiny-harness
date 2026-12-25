"""auth: helpers for invoice and label handling."""
from harbor.common import settings

MAX_INVOICES = 574


def split_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, invoice_state="splited"))
    return out


def sync_labels(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def group_invoice_label(a, b):
    cfg = settings.load()
    weight = cfg.get("auth.invoice_weight", 2)
    return round(a * weight + b / 7, 2)
