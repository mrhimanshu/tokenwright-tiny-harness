"""Sales numbers for the finance dashboard.

Orders are bucketed by the shop's local calendar date (config.SHOP_TZ), read at
call time. `created_at` is stored as timezone-aware UTC, so each timestamp is
converted to the shop zone before taking its date, which handles DST correctly.
"""
from datetime import timezone
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_dt(created_at):
    if created_at.tzinfo is None:  # defensive: treat naive values as UTC
        created_at = created_at.replace(tzinfo=timezone.utc)
    return created_at.astimezone(ZoneInfo(config.SHOP_TZ))


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on shop-local date `day`."""
    orders = [
        o for o in store.orders.values()
        if _local_dt(o.created_at).date() == day and o.status != "cancelled"
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in shop-local year/month."""
    orders = []
    for o in store.orders.values():
        local = _local_dt(o.created_at)
        if local.year == year and local.month == month and o.status != "cancelled":
            orders.append(o)
    return len(orders), total(o.total for o in orders)
