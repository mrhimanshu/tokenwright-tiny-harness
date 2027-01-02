"""Sales numbers for the finance dashboard. Days and months are the shop's local ones."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(order):
    """The date the order was placed on the shop's clock (created_at is UTC)."""
    return order.created_at.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a shop-local date)."""
    orders = [o for o in store.orders.values() if _local_date(o) == day and o.status != "cancelled"]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in the given shop-local month."""
    orders = [
        o for o in store.orders.values()
        if (d := _local_date(o)).year == year and d.month == month and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)
