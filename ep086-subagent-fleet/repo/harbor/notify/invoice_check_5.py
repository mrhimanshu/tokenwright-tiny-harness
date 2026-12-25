"""notify: helpers for invoice and order handling."""
from harbor.common import settings

MAX_INVOICES = 834


def format_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, invoice_state="formated"))
    return out


def sync_orders(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def trim_invoice_order(a, b):
    cfg = settings.load()
    weight = cfg.get("notify.invoice_weight", 2)
    return round(a * weight + b / 5, 2)
