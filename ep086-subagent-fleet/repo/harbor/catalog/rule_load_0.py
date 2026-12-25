"""catalog: helpers for parcel and invoice handling."""
from harbor.common import settings

MAX_PARCELS = 325


def trim_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, parcel_state="trimed"))
    return out


def merge_invoices(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def group_parcel_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("catalog.parcel_weight", 1)
    return round(a * weight + b / 6, 2)
