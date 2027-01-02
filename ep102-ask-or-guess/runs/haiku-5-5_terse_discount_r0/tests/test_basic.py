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


def test_promo_percent_applies_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="save10")
    assert o.meta["promo_code"] == "SAVE10"
    assert o.meta["discount"] == Money.from_str("4.99")
    assert o.subtotal == Money.from_str("44.91")
    assert o.tax == o.subtotal.times_rate("0.0625")
    assert o.total == o.subtotal + o.tax
    assert store.get_product("MUG-TI").stock == 38


def test_promo_fixed_and_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "OR", now=NOON, code=" TENOFF ")
    assert o.meta["discount"] == Money.from_str("3.99")  # capped at the $3.99 subtotal
    assert o.subtotal == Money.zero()
    assert o.total == Money.zero()


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.meta == {}
    assert o.subtotal == Money.from_str("49.90")


def test_bad_or_expired_code_takes_no_stock(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="FIVEOFF")  # expired 2026-12-31
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}


def test_promo_expiry_uses_shop_clock():
    from shopkit.pricing import promo_discount
    # 2027-03-31 23:30 New York is still the last valid day for SAVE10.
    last_day = datetime(2027, 4, 1, 3, 30, tzinfo=timezone.utc)
    assert promo_discount("SAVE10", Money(1000), last_day)[1] == Money(100)
    after = datetime(2027, 4, 1, 4, 30, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        promo_discount("SAVE10", Money(1000), after)


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
