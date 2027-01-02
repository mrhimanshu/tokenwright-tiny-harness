"""Sales numbers for the finance dashboard.

Orders are bucketed by the shop's business day, i.e. by their local date in
config.SHOP_TZ, not by the UTC date stored in created_at.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local(dt):
    """Convert an aware datetime to the shop's local clock (read at call time)."""
    return dt.astimezone(ZoneInfo(config.SHOP_TZ))


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on shop-local `day` (a date)."""
    orders = [
        o for o in store.orders.values()
        if _local(o.created_at).date() == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in shop-local year/month."""
    orders = []
    for o in store.orders.values():
        local = _local(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
