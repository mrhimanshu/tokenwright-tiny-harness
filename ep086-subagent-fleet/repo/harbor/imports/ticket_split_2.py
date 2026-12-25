"""imports: helpers for parcel and invoice handling."""
from harbor.common import settings

MAX_PARCELS = 45


def score_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, parcel_state="scoreed"))
    return out


def split_invoices(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def merge_parcel_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("imports.parcel_weight", 1)
    return round(a * weight + b / 7, 2)
