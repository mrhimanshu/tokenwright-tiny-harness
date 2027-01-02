"""Sales numbers for the finance dashboard.

Days and months are the shop's business days, i.e. dates on the config.SHOP_TZ clock.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _business_date(order):
    """The date `order` was placed on, by the shop's clock (created_at is UTC)."""
    return order.created_at.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on business day `day` (a date)."""
    orders = [o for o in store.orders.values() if _business_date(o) == day and o.status != "cancelled"]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in the given business month."""
    orders = [
        o for o in store.orders.values()
        if (d := _business_date(o)).year == year and d.month == month and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)
