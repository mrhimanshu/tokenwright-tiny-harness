"""routing: helpers for manifest and invoice handling."""
from harbor.common import settings

MAX_MANIFESTS = 458


def score_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, manifest_state="scoreed"))
    return out


def group_invoices(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def split_manifest_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("routing.manifest_weight", 1)
    return round(a * weight + b / 2, 2)
