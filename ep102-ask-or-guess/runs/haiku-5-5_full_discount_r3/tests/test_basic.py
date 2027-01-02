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


def test_percent_code_discounts_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="  save10 ")
    assert o.meta["promo_code"] == "SAVE10"
    assert o.subtotal == Money.from_str("44.91")  # 49.90 less 10%
    assert o.tax == Money.from_str("2.81")        # 6.25% of 44.91
    assert o.total == o.subtotal + o.tax


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON, code="TENOFF")
    assert o.subtotal == Money.from_str("39.90")
    assert o.tax == Money.zero()


def test_fixed_code_never_goes_negative(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.subtotal == Money.zero()
    assert o.tax == Money.zero()
    assert o.total == Money.zero()


def test_expired_code_changes_nothing(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="FIVEOFF")
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}


def test_unknown_code_changes_nothing(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}


def test_welcome_code_first_order_only(store):
    first = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    assert first.subtotal == Money.from_str("11.47")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    assert store.get_product("SOCK-W").stock == 99
    # another customer can still use it
    place_order(store, "c2", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")


def test_code_read_at_call_time(store, monkeypatch):
    from shopkit import config
    monkeypatch.setitem(config.DISCOUNTS, "NEW", {"kind": "fixed", "value": "1.00", "expires": "2027-12-31"})
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="new")
    assert o.subtotal == Money.from_str("12.49")


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
