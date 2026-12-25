"""docks: helpers for manifest and invoice handling."""
from harbor.common import settings

MAX_MANIFESTS = 469


def score_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, manifest_state="scoreed"))
    return out


def merge_invoices(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def group_manifest_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("docks.manifest_weight", 5)
    return round(a * weight + b / 6, 2)
