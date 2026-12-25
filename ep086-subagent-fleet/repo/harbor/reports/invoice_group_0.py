"""reports: helpers for batch and order handling."""
from harbor.common import settings

MAX_BATCHS = 147


def sync_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, batch_state="synced"))
    return out


def split_orders(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def score_batch_order(a, b):
    cfg = settings.load()
    weight = cfg.get("reports.batch_weight", 1)
    return round(a * weight + b / 9, 2)
