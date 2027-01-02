from datetime import date, datetime, timezone

import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.reports import daily_sales, monthly_sales


def _order_at(store, *utc):
    return place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(*utc, tzinfo=timezone.utc))


def test_late_evening_month_end_counts_on_local_date(store):
    o = _order_at(store, 2027, 2, 1, 2, 0)  # 31 Jan 21:00 in New York
    assert daily_sales(store, date(2027, 1, 31)) == (1, o.total)
    assert daily_sales(store, date(2027, 2, 1))[0] == 0
    assert monthly_sales(store, 2027, 1) == (1, o.total)
    assert monthly_sales(store, 2027, 2)[0] == 0


@pytest.mark.parametrize("utc, local_day", [
    # Winter, UTC-5: local midnight is 05:00 UTC.
    ((2027, 1, 15, 4, 59), date(2027, 1, 14)),
    ((2027, 1, 15, 5, 0), date(2027, 1, 15)),
    # Summer, UTC-4: local midnight is 04:00 UTC.
    ((2027, 7, 15, 3, 59), date(2027, 7, 14)),
    ((2027, 7, 15, 4, 0), date(2027, 7, 15)),
    # Days the clocks change (14 Mar and 7 Nov 2027).
    ((2027, 3, 15, 3, 59), date(2027, 3, 14)),
    ((2027, 3, 15, 4, 0), date(2027, 3, 15)),
    ((2027, 11, 8, 4, 59), date(2027, 11, 7)),
    ((2027, 11, 8, 5, 0), date(2027, 11, 8)),
])
def test_day_boundaries_follow_daylight_saving(store, utc, local_day):
    _order_at(store, *utc)
    assert daily_sales(store, local_day)[0] == 1


def test_timezone_setting_is_read_at_call_time(store, monkeypatch):
    _order_at(store, 2027, 1, 31, 20, 0)
    assert monthly_sales(store, 2027, 1)[0] == 1
    monkeypatch.setattr(config, "SHOP_TZ", "Asia/Tokyo")  # now 1 Feb 05:00
    assert daily_sales(store, date(2027, 2, 1))[0] == 1
    assert monthly_sales(store, 2027, 2)[0] == 1
    assert monthly_sales(store, 2027, 1)[0] == 0
