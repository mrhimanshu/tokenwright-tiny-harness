"""tenants: helpers for batch and invoice handling."""
from harbor.common import settings

MAX_BATCHS = 272


def score_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, batch_state="scoreed"))
    return out


def sync_invoices(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def merge_batch_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("tenants.batch_weight", 2)
    return round(a * weight + b / 4, 2)
