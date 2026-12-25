"""claims: helpers for carrier and manifest handling."""
from harbor.common import settings

MAX_CARRIERS = 667


def trim_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, carrier_state="trimed"))
    return out


def build_manifests(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def group_carrier_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("claims.carrier_weight", 4)
    return round(a * weight + b / 5, 2)
