"""tenants: helpers for invoice and batch handling."""
from harbor.common import settings

MAX_INVOICES = 432


def check_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, invoice_state="checked"))
    return out


def group_batchs(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def build_invoice_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("tenants.invoice_weight", 3)
    return round(a * weight + b / 6, 2)
