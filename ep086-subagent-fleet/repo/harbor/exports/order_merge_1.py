"""exports: helpers for carrier and manifest handling."""
from harbor.common import settings

MAX_CARRIERS = 807


def flag_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, carrier_state="flaged"))
    return out


def format_manifests(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def build_carrier_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("exports.carrier_weight", 2)
    return round(a * weight + b / 9, 2)
