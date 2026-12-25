"""payouts: helpers for batch and invoice handling."""
from harbor.common import settings

MAX_BATCHS = 899


def sync_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, batch_state="synced"))
    return out


def build_invoices(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def resolve_batch_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("payouts.batch_weight", 4)
    return round(a * weight + b / 8, 2)
