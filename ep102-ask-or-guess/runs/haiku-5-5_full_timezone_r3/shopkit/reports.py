"""Sales numbers for the finance dashboard.

Orders are bucketed by the shop's local calendar date (config.SHOP_TZ), read at
call time. created_at is stored as an aware UTC datetime; we convert it to the
shop zone before taking the date, so DST transitions are handled by zoneinfo.
"""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_dt(created_at):
    if created_at.tzinfo is None:  # defensive: naive values are treated as UTC
        created_at = created_at.replace(tzinfo=ZoneInfo("UTC"))
    return created_at.astimezone(ZoneInfo(config.SHOP_TZ))


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on local date `day`."""
    orders = [
        o for o in store.orders.values()
        if o.status != "cancelled" and _local_dt(o.created_at).date() == day
    ]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in local (year, month)."""
    orders = []
    for o in store.orders.values():
        if o.status == "cancelled":
            continue
        local = _local_dt(o.created_at)
        if local.year == year and local.month == month:
            orders.append(o)
    return len(orders), total(o.total for o in orders)
