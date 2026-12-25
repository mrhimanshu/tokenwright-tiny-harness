"""docks: helpers for slot and invoice handling."""
from harbor.common import settings

MAX_SLOTS = 86


def flag_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, slot_state="flaged"))
    return out


def check_invoices(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def resolve_slot_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("docks.slot_weight", 3)
    return round(a * weight + b / 4, 2)
