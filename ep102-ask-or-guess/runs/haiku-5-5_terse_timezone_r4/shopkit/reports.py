"""Sales numbers for the finance dashboard.

Orders are stored with UTC timestamps, but the shop's business day runs on
config.SHOP_TZ, so all bucketing is done on the local date.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(dt):
    """Business-day date for an aware UTC timestamp."""
    return dt.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a local shop date)."""
    orders = [
        o for o in store.orders.values()
        if _local_date(o.created_at) == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = []
    for o in store.orders.values():
        local = _local_date(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
