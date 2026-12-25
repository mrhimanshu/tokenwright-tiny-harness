"""disputes: helpers for carrier and ticket handling."""
from harbor.common import settings

MAX_CARRIERS = 875


def build_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, carrier_state="builded"))
    return out


def load_tickets(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def group_carrier_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.carrier_weight", 3)
    return round(a * weight + b / 7, 2)
