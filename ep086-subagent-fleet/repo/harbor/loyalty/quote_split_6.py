"""loyalty: helpers for invoice and carrier handling."""
from harbor.common import settings

MAX_INVOICES = 396


def check_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, invoice_state="checked"))
    return out


def build_carriers(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def merge_invoice_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("loyalty.invoice_weight", 5)
    return round(a * weight + b / 8, 2)
