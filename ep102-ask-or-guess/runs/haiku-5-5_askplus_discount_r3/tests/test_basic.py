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
    plain = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    o = place_order(store, "c2", {"MUG-TI": 2}, "NY", now=NOON, code=" save10 ")
    assert o.subtotal == Money.from_str("44.91")  # 49.90 less 10%
    assert o.tax == o.subtotal.times_rate("0.08875")
    assert o.total == o.subtotal + o.tax
    assert plain.total > o.total
    assert o.meta["promo_code"] == "SAVE10"
    assert o.meta["discount"] == Money.from_str("4.99")
    assert events.named("order.placed")[-1]["promo_code"] == "SAVE10"


def test_promo_fixed_clamps_to_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "OR", now=NOON, code="TENOFF")
    assert o.subtotal == Money.zero()
    assert o.total == Money.zero()
    assert o.meta["discount"] == Money.from_str("3.99")


def test_promo_none_is_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=None)
    assert o.subtotal == Money.from_str("49.90")
    assert "promo_code" not in o.meta


def test_promo_unknown_and_expired_rejected_without_taking_stock(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="NOPE")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="FIVEOFF")  # expired 2026-12-31
    assert store.get_product("MUG-TI").stock == 40


def test_promo_expiry_inclusive_in_shop_timezone():
    from shopkit.store import Store
    from shopkit.models import Product
    s = Store()
    s.add_product(Product("MUG-TI", "Titanium mug", Money.from_str("24.95"), stock=40))
    # 2026-12-31 23:30 New York is already 2027-01-01 UTC; expiry day still valid
    late = datetime(2027, 1, 1, 4, 30, tzinfo=timezone.utc)
    o = place_order(s, "c1", {"MUG-TI": 1}, "OR", now=late, code="FIVEOFF")
    assert o.meta["promo_code"] == "FIVEOFF"


def test_welcome_code_first_order_only(store):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    o = place_order(store, "c2", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    assert o.subtotal == Money.from_str("11.47")  # 13.49 less 15%, rounded half-up


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
