"""carriers_dhl: helpers for carrier and manifest handling."""
from harbor.common import settings

MAX_CARRIERS = 18


def group_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, carrier_state="grouped"))
    return out


def check_manifests(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def resolve_carrier_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_dhl.carrier_weight", 3)
    return round(a * weight + b / 9, 2)
