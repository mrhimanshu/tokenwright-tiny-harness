"""sla: helpers for invoice and parcel handling."""
from harbor.common import settings

MAX_INVOICES = 462


def score_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, invoice_state="scoreed"))
    return out


def build_parcels(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def flag_invoice_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("sla.invoice_weight", 5)
    return round(a * weight + b / 5, 2)
