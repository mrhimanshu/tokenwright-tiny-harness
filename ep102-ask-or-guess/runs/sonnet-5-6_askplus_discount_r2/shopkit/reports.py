"""Sales numbers for the finance dashboard."""
from .money import total


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date)."""
    orders = [o for o in store.orders.values() if o.created_at.date() == day and o.status != "cancelled"]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = [
        o for o in store.orders.values()
        if o.created_at.year == year and o.created_at.month == month and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)
