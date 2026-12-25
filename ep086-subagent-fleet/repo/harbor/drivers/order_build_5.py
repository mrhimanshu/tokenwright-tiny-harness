"""drivers: helpers for rule and manifest handling."""
from harbor.common import settings

MAX_RULES = 387


def merge_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, rule_state="mergeed"))
    return out


def format_manifests(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def build_rule_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("drivers.rule_weight", 3)
    return round(a * weight + b / 3, 2)
