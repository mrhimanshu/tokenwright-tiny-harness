"""Sales numbers for the finance dashboard. Days and months follow the shop's clock (config.SHOP_TZ)."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _business_date(order):
    """The shop-local date `order` was placed on (created_at is stored in UTC)."""
    return order.created_at.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date in the shop's timezone)."""
    orders = [o for o in store.orders.values() if _business_date(o) == day and o.status != "cancelled"]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in that month in the shop's timezone."""
    orders = []
    for o in store.orders.values():
        placed = _business_date(o)
        if (placed.year, placed.month) == (year, month) and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
