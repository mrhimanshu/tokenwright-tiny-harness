"""Sales numbers for the finance dashboard."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _shop_date(order):
    """The business day an order belongs to, on the shop's clock."""
    return order.created_at.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date in config.SHOP_TZ)."""
    orders = [o for o in store.orders.values() if _shop_date(o) == day and o.status != "cancelled"]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in that month (in config.SHOP_TZ)."""
    orders = [
        o for o in store.orders.values()
        if (_shop_date(o).year, _shop_date(o).month) == (year, month) and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)
