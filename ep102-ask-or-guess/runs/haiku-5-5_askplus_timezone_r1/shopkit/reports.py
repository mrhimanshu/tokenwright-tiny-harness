"""Sales numbers for the finance dashboard.

Orders are stored with UTC timestamps, but the business day runs on the shop's
local clock (config.SHOP_TZ). Buckets are computed in that zone so that an order
placed late in the evening lands on the day the shop actually sold it.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(dt):
    # Read SHOP_TZ at call time so tests can monkeypatch it.
    return dt.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a local date in SHOP_TZ)."""
    orders = [
        o for o in store.orders.values()
        if _local_date(o.created_at) == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = []
    for o in store.orders.values():
        local = _local_date(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
