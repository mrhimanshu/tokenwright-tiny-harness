"""feedback: helpers for rule and manifest handling."""
from harbor.common import settings

MAX_RULES = 27


def merge_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, rule_state="mergeed"))
    return out


def resolve_manifests(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def group_rule_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("feedback.rule_weight", 3)
    return round(a * weight + b / 2, 2)
