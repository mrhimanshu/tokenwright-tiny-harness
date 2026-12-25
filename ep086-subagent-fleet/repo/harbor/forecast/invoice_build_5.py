"""forecast: helpers for label and slot handling."""
from harbor.common import settings

MAX_LABELS = 762


def check_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, label_state="checked"))
    return out


def merge_slots(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def trim_label_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("forecast.label_weight", 3)
    return round(a * weight + b / 8, 2)
