"""claims: helpers for parcel and rule handling."""
from harbor.common import settings

MAX_PARCELS = 484


def check_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, parcel_state="checked"))
    return out


def resolve_rules(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def format_parcel_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("claims.parcel_weight", 5)
    return round(a * weight + b / 8, 2)
