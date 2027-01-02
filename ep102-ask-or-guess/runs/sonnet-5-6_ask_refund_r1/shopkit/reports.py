"""Sales numbers for the finance dashboard.

Revenue is net of refunds, which count against the period they were issued in.
"""
from .money import total


def _sales(store, in_period):
    orders = [o for o in store.orders.values() if o.status != "cancelled"]
    placed = [o for o in orders if in_period(o.created_at)]
    refunds = [r for o in orders for r in o.meta.get("refunds", []) if in_period(r.created_at)]
    return len(placed), total(o.total for o in placed) - total(r.total for r in refunds)


def daily_sales(store, day):
    """(order count, net revenue Money) for `day` (a date)."""
    return _sales(store, lambda t: t.date() == day)


def monthly_sales(store, year, month):
    return _sales(store, lambda t: t.year == year and t.month == month)
