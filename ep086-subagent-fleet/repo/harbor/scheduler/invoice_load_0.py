"""scheduler: helpers for invoice and slot handling."""
from harbor.common import settings

MAX_INVOICES = 79


def trim_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, invoice_state="trimed"))
    return out


def sync_slots(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def check_invoice_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.invoice_weight", 5)
    return round(a * weight + b / 6, 2)
