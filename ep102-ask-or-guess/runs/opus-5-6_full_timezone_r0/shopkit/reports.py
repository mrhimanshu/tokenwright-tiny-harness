"""Sales numbers for the finance dashboard.

Orders are stored in UTC; reports bucket them by the shop's local date (config.SHOP_TZ).
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _sales(store, matches):
    """(order count, revenue Money) for non-cancelled orders whose local date satisfies `matches`."""
    tz = ZoneInfo(config.SHOP_TZ)
    orders = [
        o for o in store.orders.values()
        if o.status != "cancelled" and matches(o.created_at.astimezone(tz).date())
    ]
    return len(orders), total(o.total for o in orders)


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date, shop local time)."""
    return _sales(store, lambda d: d == day)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in the given month, shop local time."""
    return _sales(store, lambda d: (d.year, d.month) == (year, month))
