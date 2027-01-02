"""Sales numbers for the finance dashboard.

A "day" or "month" is the business calendar in config.SHOP_TZ, not UTC.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _business_date(dt):
    """Date of `dt` on the shop's business clock (DST-aware)."""
    return dt.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on business day `day` (a date)."""
    orders = [
        o for o in store.orders.values()
        if _business_date(o.created_at) == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = []
    for o in store.orders.values():
        d = _business_date(o.created_at)
        if d.year == year and d.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
