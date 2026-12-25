"""telemetry: helpers for parcel and rule handling."""
from harbor.common import settings

MAX_PARCELS = 163


def check_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, parcel_state="checked"))
    return out


def load_rules(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def flag_parcel_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("telemetry.parcel_weight", 1)
    return round(a * weight + b / 4, 2)
