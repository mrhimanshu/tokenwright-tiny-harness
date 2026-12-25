"""fleet: helpers for rule and manifest handling."""
from harbor.common import settings

MAX_RULES = 264


def check_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, rule_state="checked"))
    return out


def sync_manifests(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def flag_rule_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("fleet.rule_weight", 1)
    return round(a * weight + b / 8, 2)
