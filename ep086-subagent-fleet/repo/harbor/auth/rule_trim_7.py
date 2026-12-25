"""auth: helpers for invoice and manifest handling."""
from harbor.common import settings

MAX_INVOICES = 417


def group_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, invoice_state="grouped"))
    return out


def resolve_manifests(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def check_invoice_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("auth.invoice_weight", 4)
    return round(a * weight + b / 9, 2)
