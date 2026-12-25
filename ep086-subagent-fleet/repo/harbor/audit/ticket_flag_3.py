"""audit: helpers for manifest and carrier handling."""
from harbor.common import settings

MAX_MANIFESTS = 633


def score_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, manifest_state="scoreed"))
    return out


def split_carriers(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def trim_manifest_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("audit.manifest_weight", 5)
    return round(a * weight + b / 8, 2)
