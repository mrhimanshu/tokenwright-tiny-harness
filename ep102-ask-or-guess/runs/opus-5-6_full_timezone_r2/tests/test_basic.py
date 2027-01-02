from datetime import datetime, timezone, date
import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_money_basics():
    assert Money.from_str("1.005") == Money(101)
    assert str(Money(1234)) == "$12.34"
    assert Money(1000).times_rate("0.08875") == Money(89)


def test_place_order(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.subtotal == Money.from_str("49.90")
    assert o.total == o.subtotal + o.tax
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.placed")[0]["order_id"] == o.id


def test_out_of_stock(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON)


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)


def _order_at(store, *utc):
    return place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(*utc, tzinfo=timezone.utc))


def test_reports_late_evening_counts_on_local_day_and_month(store):
    o = _order_at(store, 2027, 2, 1, 2, 0)  # 21:00 on 31 Jan in New York
    assert daily_sales(store, date(2027, 1, 31)) == (1, o.total)
    assert daily_sales(store, date(2027, 2, 1))[0] == 0
    assert monthly_sales(store, 2027, 1) == (1, o.total)
    assert monthly_sales(store, 2027, 2)[0] == 0


def test_reports_year_boundary(store):
    _order_at(store, 2027, 1, 1, 4, 59)  # 23:59 on 31 Dec 2026
    assert monthly_sales(store, 2026, 12)[0] == 1
    assert monthly_sales(store, 2027, 1)[0] == 0


def test_reports_follow_daylight_saving(store):
    _order_at(store, 2027, 1, 15, 4, 30)  # winter, UTC-5: 23:30 on the 14th
    _order_at(store, 2027, 7, 15, 4, 30)  # summer, UTC-4: 00:30 on the 15th
    assert daily_sales(store, date(2027, 1, 14))[0] == 1
    assert daily_sales(store, date(2027, 7, 15))[0] == 1


def test_reports_read_timezone_at_call_time(store, monkeypatch):
    _order_at(store, 2027, 1, 31, 16, 0)
    assert daily_sales(store, date(2027, 1, 31))[0] == 1
    monkeypatch.setattr(config, "SHOP_TZ", "Asia/Tokyo")  # 01:00 on 1 Feb
    assert daily_sales(store, date(2027, 2, 1))[0] == 1
    assert monthly_sales(store, 2027, 2)[0] == 1
    assert monthly_sales(store, 2027, 1)[0] == 0
