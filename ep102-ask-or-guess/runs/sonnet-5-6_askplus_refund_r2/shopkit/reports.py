"""Sales numbers for the finance dashboard."""
from .money import total
from .refunds import refunded_amount


def _summary(orders):
    """(order count, revenue net of refunds). Refunds count against the order's own date."""
    return len(orders), total(o.total - refunded_amount(o) for o in orders)


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date)."""
    return _summary([o for o in store.orders.values() if o.created_at.date() == day and o.status != "cancelled"])


def monthly_sales(store, year, month):
    return _summary([
        o for o in store.orders.values()
        if o.created_at.year == year and o.created_at.month == month and o.status != "cancelled"
    ])
