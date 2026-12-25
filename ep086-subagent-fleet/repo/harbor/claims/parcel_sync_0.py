"""claims: helpers for parcel and invoice handling."""
from harbor.common import settings

MAX_PARCELS = 155


def resolve_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, parcel_state="resolveed"))
    return out


def score_invoices(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def load_parcel_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("claims.parcel_weight", 3)
    return round(a * weight + b / 9, 2)
