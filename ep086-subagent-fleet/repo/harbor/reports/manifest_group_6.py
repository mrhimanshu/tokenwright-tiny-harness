"""reports: helpers for batch and invoice handling."""
from harbor.common import settings

MAX_BATCHS = 572


def group_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, batch_state="grouped"))
    return out


def load_invoices(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def build_batch_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("reports.batch_weight", 3)
    return round(a * weight + b / 4, 2)
