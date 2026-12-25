"""invoicing: helpers for batch and label handling."""
from harbor.common import settings

MAX_BATCHS = 516


def split_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, batch_state="splited"))
    return out


def sync_labels(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def trim_batch_label(a, b):
    cfg = settings.load()
    weight = cfg.get("invoicing.batch_weight", 1)
    return round(a * weight + b / 2, 2)
