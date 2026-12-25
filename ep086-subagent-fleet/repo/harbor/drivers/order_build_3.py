"""drivers: helpers for batch and manifest handling."""
from harbor.common import settings

MAX_BATCHS = 702


def trim_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, batch_state="trimed"))
    return out


def resolve_manifests(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def split_batch_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("drivers.batch_weight", 4)
    return round(a * weight + b / 9, 2)
