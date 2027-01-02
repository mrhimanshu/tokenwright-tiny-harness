from datetime import date, datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.reports import daily_sales, monthly_sales


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


def order_at(store, when):
    return place_order(store, "c1", {"SOCK-W": 1}, "OR", now=when)


def test_late_evening_order_counts_on_local_day_and_month(store):
    order_at(store, utc(2027, 2, 1, 2, 0))  # 21:00 on 31 Jan in New York
    assert daily_sales(store, date(2027, 1, 31))[0] == 1
    assert daily_sales(store, date(2027, 2, 1))[0] == 0
    assert monthly_sales(store, 2027, 1)[0] == 1
    assert monthly_sales(store, 2027, 2)[0] == 0


@pytest.mark.parametrize("when, local_day", [
    # winter, UTC-5: local midnight is 05:00 UTC
    (utc(2027, 1, 15, 4, 59), date(2027, 1, 14)),
    (utc(2027, 1, 15, 5, 0), date(2027, 1, 15)),
    # summer, UTC-4: local midnight is 04:00 UTC
    (utc(2027, 7, 15, 3, 59), date(2027, 7, 14)),
    (utc(2027, 7, 15, 4, 0), date(2027, 7, 15)),
    # clocks go forward on 14 Mar 2027 and back on 7 Nov 2027
    (utc(2027, 3, 15, 4, 30), date(2027, 3, 15)),
    (utc(2027, 11, 8, 4, 30), date(2027, 11, 7)),
])
def test_day_boundaries_follow_daylight_saving(store, when, local_day):
    order_at(store, when)
    assert daily_sales(store, local_day)[0] == 1


def test_timezone_is_read_at_call_time(store, monkeypatch):
    order_at(store, utc(2027, 2, 1, 2, 0))
    monkeypatch.setattr(config, "SHOP_TZ", "UTC")
    assert daily_sales(store, date(2027, 2, 1))[0] == 1
    assert monthly_sales(store, 2027, 2)[0] == 1
