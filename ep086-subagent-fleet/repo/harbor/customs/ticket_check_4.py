"""customs: helpers for invoice and order handling."""
from harbor.common import settings

MAX_INVOICES = 91


def build_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, invoice_state="builded"))
    return out


def flag_orders(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def trim_invoice_order(a, b):
    cfg = settings.load()
    weight = cfg.get("customs.invoice_weight", 3)
    return round(a * weight + b / 8, 2)
