"""Sales numbers for the finance dashboard. Days and months follow the shop's local clock."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(order, tz):
    return order.created_at.astimezone(tz).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date in config.SHOP_TZ)."""
    tz = ZoneInfo(config.SHOP_TZ)
    orders = [o for o in store.orders.values() if _local_date(o, tz) == day and o.status != "cancelled"]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in that month in config.SHOP_TZ."""
    tz = ZoneInfo(config.SHOP_TZ)
    orders = [
        o for o in store.orders.values()
        if (d := _local_date(o, tz)).year == year and d.month == month and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)
