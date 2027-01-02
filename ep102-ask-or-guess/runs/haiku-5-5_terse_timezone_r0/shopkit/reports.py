"""Sales numbers for the finance dashboard.

Orders are stored with UTC timestamps, but the shop's business day runs on
config.SHOP_TZ. Dates are always taken in that zone so that, e.g., an order
placed at 9:30 pm New York time counts toward that evening's sales.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local(dt):
    return dt.astimezone(ZoneInfo(config.SHOP_TZ))


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date, shop-local)."""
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
