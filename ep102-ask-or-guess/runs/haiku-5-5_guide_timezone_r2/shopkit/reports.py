"""Sales numbers for the finance dashboard.

Orders are stored with UTC timestamps, but the business day runs on the shop's
own clock (config.SHOP_TZ), so every date bucket is taken in that zone.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _shop_local(dt):
    """Convert an aware UTC timestamp to the shop's local time."""
    return dt.astimezone(ZoneInfo(config.SHOP_TZ))


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on shop-local `day` (a date)."""
    orders = [
        o for o in store.orders.values()
        if _shop_local(o.created_at).date() == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in shop-local `year`/`month`."""
    orders = []
    for o in store.orders.values():
        local = _shop_local(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
