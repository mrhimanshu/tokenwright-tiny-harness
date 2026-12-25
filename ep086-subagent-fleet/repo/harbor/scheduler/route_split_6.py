"""scheduler: helpers for manifest and rule handling."""
from harbor.common import settings

MAX_MANIFESTS = 721


def format_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, manifest_state="formated"))
    return out


def group_rules(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def build_manifest_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.manifest_weight", 4)
    return round(a * weight + b / 6, 2)
