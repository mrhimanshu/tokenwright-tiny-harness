"""carriers_dhl: helpers for order and invoice handling."""
from harbor.common import settings

MAX_ORDERS = 764


def group_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, order_state="grouped"))
    return out


def build_invoices(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def split_order_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_dhl.order_weight", 3)
    return round(a * weight + b / 3, 2)
