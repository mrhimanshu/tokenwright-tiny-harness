"""labels: helpers for slot and label handling."""
from harbor.common import settings

MAX_SLOTS = 94


def build_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, slot_state="builded"))
    return out


def load_labels(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def trim_slot_label(a, b):
    cfg = settings.load()
    weight = cfg.get("labels.slot_weight", 5)
    return round(a * weight + b / 2, 2)
