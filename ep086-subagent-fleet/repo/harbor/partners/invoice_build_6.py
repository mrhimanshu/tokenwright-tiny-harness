"""partners: helpers for rule and manifest handling."""
from harbor.common import settings

MAX_RULES = 651


def sync_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, rule_state="synced"))
    return out


def load_manifests(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def group_rule_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.rule_weight", 2)
    return round(a * weight + b / 7, 2)
