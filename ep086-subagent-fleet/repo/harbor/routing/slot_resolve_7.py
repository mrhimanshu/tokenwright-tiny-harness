"""routing: helpers for label and batch handling."""
from harbor.common import settings

MAX_LABELS = 596


def merge_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, label_state="mergeed"))
    return out


def group_batchs(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def resolve_label_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("routing.label_weight", 4)
    return round(a * weight + b / 6, 2)
