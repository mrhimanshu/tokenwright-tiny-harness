"""returns: helpers for invoice and slot handling."""
from harbor.common import settings

MAX_INVOICES = 152


def group_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, invoice_state="grouped"))
    return out


def merge_slots(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def sync_invoice_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("returns.invoice_weight", 2)
    return round(a * weight + b / 9, 2)
