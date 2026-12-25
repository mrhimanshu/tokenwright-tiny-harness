"""customs: helpers for invoice and carrier handling."""
from harbor.common import settings

MAX_INVOICES = 39


def load_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, invoice_state="loaded"))
    return out


def flag_carriers(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def resolve_invoice_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("customs.invoice_weight", 1)
    return round(a * weight + b / 8, 2)
