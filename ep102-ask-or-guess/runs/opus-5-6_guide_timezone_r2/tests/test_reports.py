from datetime import date, datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales

NONE = (0, Money(0))


@pytest.fixture(autouse=True)
def _new_york(monkeypatch):
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")


def _order(store, *utc):
    return place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(*utc, tzinfo=timezone.utc))


def test_late_evening_order_counts_on_shop_day(store):
    o = _order(store, 2027, 1, 15, 3, 30)  # 22:30 on the 14th in New York
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert daily_sales(store, date(2027, 1, 15)) == NONE


@pytest.mark.parametrize("utc, day", [
    ((2027, 1, 15, 4, 59), date(2027, 1, 14)),  # winter, UTC-5
    ((2027, 1, 15, 5, 0), date(2027, 1, 15)),
    ((2027, 7, 15, 3, 59), date(2027, 7, 14)),  # summer, UTC-4
    ((2027, 7, 15, 4, 0), date(2027, 7, 15)),
])
def test_day_boundary_follows_dst(store, utc, day):
    o = _order(store, *utc)
    assert daily_sales(store, day) == (1, o.total)


def test_month_and_year_boundary(store):
    o = _order(store, 2027, 1, 1, 3, 0)  # 22:00 on Dec 31 in New York
    assert monthly_sales(store, 2026, 12) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == NONE


def test_timezone_setting_is_read_at_call_time(store, monkeypatch):
    o = _order(store, 2027, 1, 31, 16, 0)
    assert daily_sales(store, date(2027, 1, 31)) == (1, o.total)
    monkeypatch.setattr(config, "SHOP_TZ", "Asia/Tokyo")  # 01:00 on Feb 1
    assert daily_sales(store, date(2027, 2, 1)) == (1, o.total)
    assert monthly_sales(store, 2027, 2) == (1, o.total)
