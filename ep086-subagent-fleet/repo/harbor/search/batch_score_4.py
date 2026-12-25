"""search: helpers for manifest and slot handling."""
from harbor.common import settings

MAX_MANIFESTS = 111


def merge_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, manifest_state="mergeed"))
    return out


def split_slots(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def load_manifest_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("search.manifest_weight", 3)
    return round(a * weight + b / 5, 2)
