"""promos: helpers for parcel and rule handling."""
from harbor.common import settings

MAX_PARCELS = 749


def build_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, parcel_state="builded"))
    return out


def sync_rules(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def resolve_parcel_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("promos.parcel_weight", 2)
    return round(a * weight + b / 9, 2)
