"""labels: helpers for parcel and rule handling."""
from harbor.common import settings

MAX_PARCELS = 42


def trim_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, parcel_state="trimed"))
    return out


def group_rules(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def sync_parcel_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("labels.parcel_weight", 4)
    return round(a * weight + b / 5, 2)
