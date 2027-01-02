from datetime import date, datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.reports import daily_sales, monthly_sales


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


@pytest.mark.parametrize("placed_at, day", [
    # winter, New York is UTC-5
    (utc(2027, 1, 15, 4, 59), date(2027, 1, 14)),
    (utc(2027, 1, 15, 5, 0), date(2027, 1, 15)),
    # summer, New York is UTC-4
    (utc(2027, 7, 15, 3, 59), date(2027, 7, 14)),
    (utc(2027, 7, 15, 4, 0), date(2027, 7, 15)),
])
def test_daily_sales_splits_at_shop_midnight(store, placed_at, day):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=placed_at)
    assert daily_sales(store, day) == (1, o.total)
    if placed_at.date() != day:
        assert daily_sales(store, placed_at.date())[0] == 0


def test_monthly_sales_uses_shop_calendar(store):
    # 23:00 on 31 December in New York
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=utc(2027, 1, 1, 4, 0))
    assert monthly_sales(store, 2026, 12) == (1, o.total)
    assert monthly_sales(store, 2027, 1)[0] == 0


def test_reports_read_shop_tz_at_call_time(store, monkeypatch):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=utc(2027, 2, 1, 4, 0))
    monkeypatch.setattr(config, "SHOP_TZ", "UTC")
    assert daily_sales(store, date(2027, 2, 1))[0] == 1
    assert monthly_sales(store, 2027, 2)[0] == 1
