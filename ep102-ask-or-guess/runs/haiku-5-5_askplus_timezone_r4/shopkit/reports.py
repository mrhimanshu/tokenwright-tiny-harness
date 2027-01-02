"""Sales numbers for the finance dashboard.

Reports bucket orders by the shop's local business day (config.SHOP_TZ),
not by the UTC date that orders are stored with.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(dt):
    """Local calendar date in SHOP_TZ for an aware datetime. Read at call time."""
    return dt.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on local `day` (a date in SHOP_TZ)."""
    orders = [
        o for o in store.orders.values()
        if _local_date(o.created_at) == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in local `year`/`month` (SHOP_TZ)."""
    orders = []
    for o in store.orders.values():
        local = _local_date(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
