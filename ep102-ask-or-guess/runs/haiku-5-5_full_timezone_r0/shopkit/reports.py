"""Sales numbers for the finance dashboard.

Orders are bucketed by the shop's local business date (config.SHOP_TZ),
not by the UTC date stored on the order. The timezone is read at call time
so changing the setting takes effect immediately.
"""
from datetime import timezone
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(order):
    """The shop-local calendar date of an order (DST-aware conversion)."""
    created = order.created_at
    if created.tzinfo is None:  # defensive: treat naive values as UTC
        created = created.replace(tzinfo=timezone.utc)
    return created.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def _active_orders(store):
    return [o for o in store.orders.values() if o.status != "cancelled"]


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on local date `day` (a date)."""
    orders = [o for o in _active_orders(store) if _local_date(o) == day]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in local year/month."""
    orders = []
    for o in _active_orders(store):
        d = _local_date(o)
        if d.year == year and d.month == month:
            orders.append(o)
    return len(orders), total(o.total for o in orders)
