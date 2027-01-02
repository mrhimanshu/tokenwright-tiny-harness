"""Sales numbers for the finance dashboard.

Orders are bucketed by the shop's local date (config.SHOP_TZ), read at call
time so changing the setting takes effect immediately. zoneinfo handles DST.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(created_at):
    """Shop-local calendar date for an order timestamp."""
    if created_at.tzinfo is None:  # naive values are assumed to be UTC
        created_at = created_at.replace(tzinfo=timezone.utc)
    return created_at.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on local date `day`."""
    orders = [
        o for o in store.orders.values()
        if _local_date(o.created_at) == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in local year-month."""
    orders = []
    for o in store.orders.values():
        d = _local_date(o.created_at)
        if d.year == year and d.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
