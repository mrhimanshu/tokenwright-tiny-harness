"""disputes: helpers for label and parcel handling."""
from harbor.common import settings

MAX_LABELS = 655


def load_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, label_state="loaded"))
    return out


def merge_parcels(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def split_label_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.label_weight", 4)
    return round(a * weight + b / 2, 2)
