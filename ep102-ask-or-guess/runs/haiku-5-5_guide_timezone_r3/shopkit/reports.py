"""Sales numbers for the finance dashboard.

Orders are stored with a UTC created_at, but the business day runs on the
shop's clock (config.SHOP_TZ), so every bucket is computed in that zone.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local(dt):
    """Convert an aware UTC timestamp to the shop's local time."""
    return dt.astimezone(ZoneInfo(config.SHOP_TZ))


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a shop-local date)."""
    orders = [
        o for o in store.orders.values()
        if _local(o.created_at).date() == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = []
    for o in store.orders.values():
        local = _local(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
