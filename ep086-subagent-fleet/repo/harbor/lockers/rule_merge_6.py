"""lockers: helpers for manifest and rule handling."""
from harbor.common import settings

MAX_MANIFESTS = 548


def split_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, manifest_state="splited"))
    return out


def group_rules(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def sync_manifest_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("lockers.manifest_weight", 5)
    return round(a * weight + b / 7, 2)
