"""search: helpers for batch and invoice handling."""
from harbor.common import settings

MAX_BATCHS = 400


def resolve_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, batch_state="resolveed"))
    return out


def flag_invoices(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def check_batch_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("search.batch_weight", 2)
    return round(a * weight + b / 9, 2)
