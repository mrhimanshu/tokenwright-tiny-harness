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


@pytest.mark.parametrize("placed_utc, day", [
    (datetime(2027, 2, 1, 4, 59, tzinfo=timezone.utc), date(2027, 1, 31)),  # 23:59 EST
    (datetime(2027, 2, 1, 5, 0, tzinfo=timezone.utc), date(2027, 2, 1)),  # 00:00 EST
    (datetime(2027, 7, 1, 3, 59, tzinfo=timezone.utc), date(2027, 6, 30)),  # 23:59 EDT
    (datetime(2027, 7, 1, 4, 0, tzinfo=timezone.utc), date(2027, 7, 1)),  # 00:00 EDT
    (datetime(2027, 1, 1, 2, 0, tzinfo=timezone.utc), date(2026, 12, 31)),  # year boundary
])
def test_reports_use_shop_business_day(store, placed_utc, day):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=placed_utc)
    assert daily_sales(store, day) == (1, o.total)
    assert monthly_sales(store, day.year, day.month) == (1, o.total)
    if placed_utc.date() != day:
        assert daily_sales(store, placed_utc.date())[0] == 0
        assert monthly_sales(store, placed_utc.year, placed_utc.month)[0] == 0


def test_reports_read_shop_tz_at_call_time(store, monkeypatch):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(2027, 1, 31, 16, 0, tzinfo=timezone.utc))
    assert daily_sales(store, date(2027, 1, 31))[0] == 1
    monkeypatch.setattr(config, "SHOP_TZ", "Asia/Tokyo")
    assert daily_sales(store, date(2027, 2, 1))[0] == 1
    assert monthly_sales(store, 2027, 2)[0] == 1
