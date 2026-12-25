"""notify: helpers for carrier and ticket handling."""
from harbor.common import settings

MAX_CARRIERS = 542


def sync_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, carrier_state="synced"))
    return out


def score_tickets(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def group_carrier_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("notify.carrier_weight", 3)
    return round(a * weight + b / 4, 2)
