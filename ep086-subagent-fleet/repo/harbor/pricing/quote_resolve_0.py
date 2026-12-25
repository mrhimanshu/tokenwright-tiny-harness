"""pricing: helpers for invoice and manifest handling."""
from harbor.common import settings

MAX_INVOICES = 60


def group_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, invoice_state="grouped"))
    return out


def flag_manifests(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def build_invoice_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("pricing.invoice_weight", 4)
    return round(a * weight + b / 5, 2)
