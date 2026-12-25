"""carriers_ups: helpers for manifest and batch handling."""
from harbor.common import settings

MAX_MANIFESTS = 646


def merge_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, manifest_state="mergeed"))
    return out


def group_batchs(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def flag_manifest_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_ups.manifest_weight", 2)
    return round(a * weight + b / 8, 2)
