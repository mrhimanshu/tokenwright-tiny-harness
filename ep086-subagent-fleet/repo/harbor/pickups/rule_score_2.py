"""pickups: helpers for slot and invoice handling."""
from harbor.common import settings

MAX_SLOTS = 194


def check_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, slot_state="checked"))
    return out


def score_invoices(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def merge_slot_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("pickups.slot_weight", 1)
    return round(a * weight + b / 4, 2)
