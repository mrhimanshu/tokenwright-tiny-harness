"""claims: helpers for invoice and manifest handling."""
from harbor.common import settings

MAX_INVOICES = 159


def check_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, invoice_state="checked"))
    return out


def build_manifests(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def group_invoice_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("claims.invoice_weight", 2)
    return round(a * weight + b / 3, 2)
