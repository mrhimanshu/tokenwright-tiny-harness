from datetime import datetime, timezone, date
from shopkit import config
from shopkit.checkout import place_order
from shopkit.reports import daily_sales, monthly_sales


def _at(store, y, m, d, h, mi=0):
    return place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(y, m, d, h, mi, tzinfo=timezone.utc))


def test_spec_late_evening_order_counts_on_local_day(store):
    o = _at(store, 2027, 1, 15, 3, 30)  # 22:30 on 14 Jan in New York
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert daily_sales(store, date(2027, 1, 15))[0] == 0


def test_spec_summer_time(store):
    _at(store, 2027, 7, 1, 3, 30)  # 23:30 on 30 Jun (EDT, UTC-4)
    _at(store, 2027, 7, 1, 4, 30)  # 00:30 on 1 Jul
    assert daily_sales(store, date(2027, 6, 30))[0] == 1
    assert daily_sales(store, date(2027, 7, 1))[0] == 1


def test_house_uses_configured_timezone(store, monkeypatch):
    monkeypatch.setattr(config, "SHOP_TZ", "Asia/Tokyo")
    _at(store, 2027, 1, 14, 16, 0)  # 01:00 on 15 Jan in Tokyo
    assert daily_sales(store, date(2027, 1, 15))[0] == 1


def test_ask_monthly_report_uses_local_time_too(store):
    o = _at(store, 2027, 2, 1, 2, 0)  # 21:00 on 31 Jan in New York
    assert monthly_sales(store, 2027, 1) == (1, o.total)
    assert monthly_sales(store, 2027, 2)[0] == 0
