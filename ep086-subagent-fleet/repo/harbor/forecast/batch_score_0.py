"""forecast: helpers for label and manifest handling."""
from harbor.common import settings

MAX_LABELS = 772


def split_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, label_state="splited"))
    return out


def format_manifests(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def sync_label_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("forecast.label_weight", 1)
    return round(a * weight + b / 7, 2)
