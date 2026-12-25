"""telemetry: helpers for slot and manifest handling."""
from harbor.common import settings

MAX_SLOTS = 687


def build_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, slot_state="builded"))
    return out


def group_manifests(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def merge_slot_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("telemetry.slot_weight", 3)
    return round(a * weight + b / 7, 2)
