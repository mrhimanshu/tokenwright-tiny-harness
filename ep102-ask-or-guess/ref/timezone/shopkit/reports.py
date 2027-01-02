"""Sales numbers for the finance dashboard."""
from zoneinfo import ZoneInfo

from . import config
from .money import total


def local_date(dt):
    return dt.astimezone(ZoneInfo(config.SHOP_TZ)).date()


def _live(store):
    return [o for o in store.orders.values() if o.status != "cancelled"]


def daily_sales(store, day):
    """(order count, revenue Money) for orders placed on `day` (a date, shop time)."""
    orders = [o for o in _live(store) if local_date(o.created_at) == day]
    return len(orders), total(o.total for o in orders)


def monthly_sales(store, year, month):
    orders = [o for o in _live(store) if (local_date(o.created_at).year, local_date(o.created_at).month) == (year, month)]
    return len(orders), total(o.total for o in orders)
