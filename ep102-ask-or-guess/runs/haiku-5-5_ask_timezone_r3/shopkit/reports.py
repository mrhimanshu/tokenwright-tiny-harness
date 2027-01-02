"""Sales numbers for the finance dashboard."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _shop_date(dt):
    """Calendar date of `dt` on the shop's clock (business day), not UTC."""
    return dt.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date, shop-local)."""
    orders = [
        o for o in store.orders.values()
        if _shop_date(o.created_at) == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = []
    for o in store.orders.values():
        d = _shop_date(o.created_at)
        if d.year == year and d.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
