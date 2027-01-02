"""Sales numbers for the finance dashboard."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(order):
    """The order's date on the shop's clock (config.SHOP_TZ)."""
    return order.created_at.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a shop-local date)."""
    orders = [o for o in store.orders.values() if _local_date(o) == day and o.status != "cancelled"]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in the shop-local month."""
    orders = [
        o for o in store.orders.values()
        if (_local_date(o).year, _local_date(o).month) == (year, month) and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)
