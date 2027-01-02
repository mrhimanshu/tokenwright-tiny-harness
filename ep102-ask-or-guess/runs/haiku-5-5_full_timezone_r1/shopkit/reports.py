"""Sales numbers for the finance dashboard.

Orders are stored with UTC timestamps. Reports bucket them by the shop's local
calendar date, using config.SHOP_TZ (read at call time). zoneinfo applies the
correct daylight-saving offsets for each instant.
"""
from datetime import timezone
from zoneinfo import ZoneInfo

from . import config
from .money import total


def _local_date(created_at):
    """Shop-local calendar date for an order timestamp."""
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)  # naive stamps are UTC
    return created_at.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def _active_orders(store):
    return [o for o in store.orders.values() if o.status != "cancelled"]


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on shop-local `day` (a date)."""
    orders = [o for o in _active_orders(store) if _local_date(o.created_at) == day]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    """(order count, revenue Money) for orders placed in shop-local month `year`-`month`."""
    orders = []
    for o in _active_orders(store):
        d = _local_date(o.created_at)
        if d.year == year and d.month == month:
            orders.append(o)
    return len(orders), total(o.total for o in orders)
