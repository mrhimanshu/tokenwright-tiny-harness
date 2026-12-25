"""auth: helpers for invoice and carrier handling."""
from harbor.common import settings

MAX_INVOICES = 417


def load_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, invoice_state="loaded"))
    return out


def sync_carriers(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def flag_invoice_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("auth.invoice_weight", 2)
    return round(a * weight + b / 6, 2)
