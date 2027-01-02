from datetime import date, datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales

NONE = (0, Money(0))


def order_at(store, *utc):
    return place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(*utc, tzinfo=timezone.utc))


def test_late_evening_order_counts_on_local_day_and_month(store):
    o = order_at(store, 2027, 2, 1, 2, 0)  # 21:00 EST on 31 Jan
    assert daily_sales(store, date(2027, 1, 31)) == (1, o.total)
    assert daily_sales(store, date(2027, 2, 1)) == NONE
    assert monthly_sales(store, 2027, 1) == (1, o.total)
    assert monthly_sales(store, 2027, 2) == NONE


def test_year_boundary(store):
    o = order_at(store, 2027, 1, 1, 3, 0)
    assert monthly_sales(store, 2026, 12) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == NONE


@pytest.mark.parametrize("utc, local_day", [
    ((2027, 1, 15, 4, 30), date(2027, 1, 14)),  # 23:30 EST
    ((2027, 7, 15, 4, 30), date(2027, 7, 15)),  # 00:30 EDT
    ((2027, 3, 14, 4, 30), date(2027, 3, 13)),  # clocks go forward later that day
    ((2027, 3, 15, 4, 30), date(2027, 3, 15)),
    ((2027, 11, 7, 4, 30), date(2027, 11, 7)),  # clocks go back later that day
    ((2027, 11, 8, 4, 30), date(2027, 11, 7)),
])
def test_daylight_saving(store, utc, local_day):
    o = order_at(store, *utc)
    assert daily_sales(store, local_day) == (1, o.total)


def test_timezone_setting_is_read_at_call_time(store, monkeypatch):
    o = order_at(store, 2027, 1, 31, 16, 0)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
    monkeypatch.setattr(config, "SHOP_TZ", "Asia/Tokyo")  # 01:00 on 1 Feb
    assert daily_sales(store, date(2027, 2, 1)) == (1, o.total)
    assert monthly_sales(store, 2027, 2) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == NONE


def test_cancelled_orders_excluded(store):
    order_at(store, 2027, 2, 1, 2, 0).status = "cancelled"
    assert daily_sales(store, date(2027, 1, 31)) == NONE
    assert monthly_sales(store, 2027, 1) == NONE
