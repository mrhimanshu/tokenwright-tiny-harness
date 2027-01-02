from datetime import date, datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.reports import daily_sales, monthly_sales


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


@pytest.mark.parametrize("placed, local_day", [
    (utc(2027, 1, 15, 4, 59), date(2027, 1, 14)),  # 23:59 EST
    (utc(2027, 1, 15, 5, 0), date(2027, 1, 15)),   # 00:00 EST
    (utc(2027, 7, 15, 3, 59), date(2027, 7, 14)),  # 23:59 EDT
    (utc(2027, 7, 15, 4, 0), date(2027, 7, 15)),   # 00:00 EDT
])
def test_daily_sales_uses_shop_date(store, placed, local_day):
    o = place_order(store, "c1", {"SOCK-W": 1}, "CA", now=placed)
    assert daily_sales(store, local_day) == (1, o.total)
    if placed.date() != local_day:
        assert daily_sales(store, placed.date())[0] == 0


def test_monthly_sales_uses_shop_date(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "NY", now=utc(2027, 1, 1, 2, 0))  # Dec 31, 21:00
    assert monthly_sales(store, 2026, 12) == (1, o.total)
    assert monthly_sales(store, 2027, 1)[0] == 0


def test_shop_tz_is_read_at_call_time(store, monkeypatch):
    place_order(store, "c1", {"SOCK-W": 1}, "NY", now=utc(2027, 1, 15, 2, 0))
    monkeypatch.setattr(config, "SHOP_TZ", "UTC")
    assert daily_sales(store, date(2027, 1, 15))[0] == 1
