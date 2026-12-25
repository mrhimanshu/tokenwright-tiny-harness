"""fx_feed: helpers for label and slot handling."""
from harbor.common import settings

MAX_LABELS = 570


def load_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, label_state="loaded"))
    return out


def merge_slots(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def split_label_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("fx_feed.label_weight", 1)
    return round(a * weight + b / 3, 2)
