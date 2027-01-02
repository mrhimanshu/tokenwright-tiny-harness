"""Sales numbers for the finance dashboard."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _sales_where(store, matches):
    """(order count, revenue Money) for non-cancelled orders whose shop-local date matches."""
    tz = ZoneInfo(config.SHOP_TZ)
    orders = [
        o for o in store.orders.values()
        if o.status != "cancelled" and matches(o.created_at.astimezone(tz).date())
    ]
    return len(orders), total(o.total for o in orders)


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date in config.SHOP_TZ)."""
    return _sales_where(store, lambda d: d == day)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in that month (in config.SHOP_TZ)."""
    return _sales_where(store, lambda d: (d.year, d.month) == (year, month))
