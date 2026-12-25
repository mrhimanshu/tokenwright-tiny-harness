"""payouts: helpers for invoice and carrier handling."""
from harbor.common import settings

MAX_INVOICES = 46


def format_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, invoice_state="formated"))
    return out


def group_carriers(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def trim_invoice_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("payouts.invoice_weight", 3)
    return round(a * weight + b / 3, 2)
