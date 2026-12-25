"""docks: helpers for carrier and manifest handling."""
from harbor.common import settings

MAX_CARRIERS = 395


def merge_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, carrier_state="mergeed"))
    return out


def load_manifests(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def flag_carrier_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("docks.carrier_weight", 4)
    return round(a * weight + b / 7, 2)
