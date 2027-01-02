from datetime import datetime, timezone, date

from shopkit import config
from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales


def _order_at(store, utc_dt):
    return place_order(store, "c1", {"SOCK-W": 1}, "OR", now=utc_dt)


def test_late_evening_new_york_counts_in_january(store, monkeypatch):
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")
    # 2027-01-31 21:00 EST == 2027-02-01 02:00 UTC
    o = _order_at(store, datetime(2027, 2, 1, 2, 0, tzinfo=timezone.utc))
    assert daily_sales(store, date(2027, 1, 31)) == (1, o.total)
    assert daily_sales(store, date(2027, 2, 1)) == (0, Money(0))
    assert monthly_sales(store, 2027, 1) == (1, o.total)
    assert monthly_sales(store, 2027, 2) == (0, Money(0))


def test_dst_spring_forward_boundary(store, monkeypatch):
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")
    # DST starts 2027-03-14 at 02:00 local (07:00 UTC). 23:30 EST on 03-13 = 04:30 UTC 03-14.
    o = _order_at(store, datetime(2027, 3, 14, 4, 30, tzinfo=timezone.utc))
    assert daily_sales(store, date(2027, 3, 13)) == (1, o.total)
    assert daily_sales(store, date(2027, 3, 14)) == (0, Money(0))


def test_timezone_read_at_call_time(store, monkeypatch):
    o = _order_at(store, datetime(2027, 1, 15, 3, 0, tzinfo=timezone.utc))
    monkeypatch.setattr(config, "SHOP_TZ", "UTC")
    assert daily_sales(store, date(2027, 1, 15)) == (1, o.total)
    monkeypatch.setattr(config, "SHOP_TZ", "America/New_York")
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert daily_sales(store, date(2027, 1, 15)) == (0, Money(0))
