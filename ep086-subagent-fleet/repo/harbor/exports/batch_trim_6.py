"""exports: helpers for label and slot handling."""
from harbor.common import settings

MAX_LABELS = 556


def flag_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, label_state="flaged"))
    return out


def load_slots(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def group_label_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("exports.label_weight", 2)
    return round(a * weight + b / 6, 2)
