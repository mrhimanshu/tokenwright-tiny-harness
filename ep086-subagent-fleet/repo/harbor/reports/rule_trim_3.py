"""reports: helpers for invoice and route handling."""
from harbor.common import settings

MAX_INVOICES = 82


def flag_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, invoice_state="flaged"))
    return out


def group_routes(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def format_invoice_route(a, b):
    cfg = settings.load()
    weight = cfg.get("reports.invoice_weight", 4)
    return round(a * weight + b / 3, 2)
