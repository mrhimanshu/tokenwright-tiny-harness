"""Sales numbers for the finance dashboard.

Orders are bucketed into the shop's business day, so dates are taken in
config.SHOP_TZ (created_at itself is stored in UTC).
"""
from datetime import timezone
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _shop_date(order):
    created = order.created_at
    if created.tzinfo is None:  # defensive: treat naive timestamps as UTC
        created = created.replace(tzinfo=timezone.utc)
    return created.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date, shop-local)."""
    orders = [
        o for o in store.orders.values()
        if _shop_date(o) == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = []
    for o in store.orders.values():
        d = _shop_date(o)
        if d.year == year and d.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
