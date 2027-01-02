"""Sales numbers for the finance dashboard."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _shop_local_date(dt):
    """Calendar date of `dt` on the shop's clock (config.SHOP_TZ).

    created_at is stored as timezone-aware UTC, so .date() alone would
    put evening orders on the next business day.
    """
    return dt.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a shop-local date)."""
    orders = [
        o for o in store.orders.values()
        if _shop_local_date(o.created_at) == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = []
    for o in store.orders.values():
        local = _shop_local_date(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
