"""disputes: helpers for manifest and quote handling."""
from harbor.common import settings

MAX_MANIFESTS = 154


def group_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, manifest_state="grouped"))
    return out


def score_quotes(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def merge_manifest_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.manifest_weight", 3)
    return round(a * weight + b / 2, 2)
