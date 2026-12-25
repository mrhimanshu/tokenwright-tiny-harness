"""invoicing: helpers for manifest and label handling."""
from harbor.common import settings

MAX_MANIFESTS = 570


def check_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, manifest_state="checked"))
    return out


def build_labels(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def split_manifest_label(a, b):
    cfg = settings.load()
    weight = cfg.get("invoicing.manifest_weight", 2)
    return round(a * weight + b / 5, 2)
