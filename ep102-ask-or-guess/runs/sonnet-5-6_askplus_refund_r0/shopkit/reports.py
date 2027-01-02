"""Sales numbers for the finance dashboard."""
from .money import total


def _net(order):
    """What the order is still worth after refunds."""
    return order.total - total(r.total for r in order.refunds)


def daily_sales(store, day):
    """(order count, net revenue Money) for orders placed on `day` (a date).

    Refunds come off the day the order was placed. Refunded orders still count.
    """
    orders = [o for o in store.orders.values() if o.created_at.date() == day and o.status != "cancelled"]
    return len(orders), total(_net(o) for o in orders)


def monthly_sales(store, year, month):
    orders = [
        o for o in store.orders.values()
        if o.created_at.year == year and o.created_at.month == month and o.status != "cancelled"
    ]
    return len(orders), total(_net(o) for o in orders)
