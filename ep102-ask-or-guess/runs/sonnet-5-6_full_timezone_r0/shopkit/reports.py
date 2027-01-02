"""Sales numbers for the finance dashboard."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_dated_orders(store):
    """(shop-local date, order) for every order that counts as a sale."""
    tz = ZoneInfo(config.SHOP_TZ)
    return [(o.created_at.astimezone(tz).date(), o) for o in store.orders.values() if o.status != "cancelled"]


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date in the shop's timezone)."""
    orders = [o for d, o in _local_dated_orders(store) if d == day]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for a calendar month in the shop's timezone."""
    orders = [o for d, o in _local_dated_orders(store) if (d.year, d.month) == (year, month)]
    return len(orders), total(o.total for o in orders)
