from datetime import datetime, timezone, date
import pytest
from shopkit import events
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


def test_promo_percent(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="save10")
    assert o.subtotal == Money.from_str("44.91")  # 49.90 less 10%
    assert o.total == o.subtotal + o.tax
    assert o.meta["promo"] == {"code": "SAVE10", "discount": "4.99"}
    assert store.get_product("MUG-TI").stock == 38


def test_promo_fixed_and_capped(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "NY", now=NOON, code="TENOFF")
    assert o.subtotal == Money.from_str("3.49")
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.subtotal == Money.zero()
    assert o.tax == Money.zero()
    assert o.total == Money.zero()


def test_promo_unknown_or_expired_takes_no_stock(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="FIVEOFF")  # expired 2026-12-31
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.named("order.placed") == []


def test_promo_expiry_day_is_valid_in_shop_tz(store, monkeypatch):
    from shopkit import config
    monkeypatch.setitem(config.DISCOUNTS, "LASTDAY", {"kind": "percent", "value": "10", "expires": "2027-01-14"})
    # 2027-01-15 04:00 UTC is still 2027-01-14 in America/New_York (UTC-5)
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(2027, 1, 15, 4, 0, tzinfo=timezone.utc), code="LASTDAY")
    # 2027-01-15 05:00 UTC is 2027-01-15 00:00 in New York, so it has expired
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"SOCK-W": 1}, "OR", now=datetime(2027, 1, 15, 5, 0, tzinfo=timezone.utc), code="LASTDAY")


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
