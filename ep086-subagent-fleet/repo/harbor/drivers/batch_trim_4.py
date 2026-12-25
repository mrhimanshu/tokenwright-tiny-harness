"""drivers: helpers for order and invoice handling."""
from harbor.common import settings

MAX_ORDERS = 658


def build_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, order_state="builded"))
    return out


def group_invoices(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def format_order_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("drivers.order_weight", 2)
    return round(a * weight + b / 2, 2)
