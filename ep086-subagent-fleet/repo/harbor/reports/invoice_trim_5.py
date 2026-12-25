"""reports: helpers for order and ticket handling."""
from harbor.common import settings

MAX_ORDERS = 761


def format_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, order_state="formated"))
    return out


def build_tickets(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def trim_order_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("reports.order_weight", 2)
    return round(a * weight + b / 2, 2)
