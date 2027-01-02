from datetime import date, datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales


def _order(store, *when):
    return place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(*when, tzinfo=timezone.utc))


@pytest.mark.parametrize("when, day", [
    ((2027, 1, 15, 4, 59), date(2027, 1, 14)),  # 23:59 EST
    ((2027, 1, 15, 5, 0), date(2027, 1, 15)),   # 00:00 EST
    ((2027, 7, 15, 3, 59), date(2027, 7, 14)),  # 23:59 EDT
    ((2027, 7, 15, 4, 0), date(2027, 7, 15)),   # 00:00 EDT
])
def test_daily_sales_uses_shop_day(store, when, day):
    o = _order(store, *when)
    assert daily_sales(store, day) == (1, o.total)
    other = date(day.year, day.month, 29 - day.day)  # 14 <-> 15
    assert daily_sales(store, other) == (0, Money(0))


def test_monthly_sales_uses_shop_month(store):
    o = _order(store, 2027, 1, 1, 4, 59)  # 23:59 on Dec 31 in New York
    assert monthly_sales(store, 2026, 12) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (0, Money(0))


def test_reports_read_timezone_at_call_time(store, monkeypatch):
    o = _order(store, 2027, 2, 1, 2, 0)
    monkeypatch.setattr(config, "SHOP_TZ", "UTC")
    assert daily_sales(store, date(2027, 2, 1)) == (1, o.total)
    assert monthly_sales(store, 2027, 2) == (1, o.total)
