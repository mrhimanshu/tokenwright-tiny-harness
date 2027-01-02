"""Sales numbers for the finance dashboard.

Business days and months are defined on the shop's clock (config.SHOP_TZ),
not UTC. Order timestamps are stored as aware UTC datetimes.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _shop_local(dt):
    return dt.astimezone(ZoneInfo(config.SHOP_TZ))


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on shop-local `day` (a date)."""
    orders = [
        o for o in store.orders.values()
        if _shop_local(o.created_at).date() == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = []
    for o in store.orders.values():
        local = _shop_local(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
