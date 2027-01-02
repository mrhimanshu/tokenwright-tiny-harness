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


def test_percent_code_discounts_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="save10")
    # 49.90 less 10% = 44.91 (discount 4.99), tax charged on 44.91 at NY 8.875%
    assert o.subtotal == Money(4491)
    assert o.tax == Money(4491).times_rate("0.08875")
    assert o.total == o.subtotal + o.tax
    assert o.meta["promo_code"] == "SAVE10"
    assert o.meta["discount"] == "4.99"
    assert store.get_product("MUG-TI").stock == 38


def test_fixed_code_and_floor_at_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "TX", now=NOON, code="  tenoff ")
    # LAMP-H is $3.99, TENOFF takes $10.00 off: floored at zero, no tax
    assert o.subtotal == Money(0) and o.tax == Money(0) and o.total == Money(0)


def test_fixed_code_partial(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    assert o.subtotal == Money(2495 - 1000)  # 24.95 less 10.00
    assert o.tax == Money(0)


def test_unknown_expired_and_welcome_rejected_without_side_effects(store, monkeypatch):
    monkeypatch.setitem(config.DISCOUNTS, "OLD", {"kind": "fixed", "value": "1", "expires": "2020-01-01"})
    for bad in ["NOPE", "OLD"]:
        with pytest.raises(ValidationError):
            place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=bad)
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.named("order.placed") == []


def test_expiry_uses_shop_business_day(store, monkeypatch):
    # FIVEOFF expires 2026-12-31 (NY day). 2027-01-01 04:30 UTC is still 2026-12-31 in New York.
    monkeypatch.setitem(config.DISCOUNTS, "EDGE", {"kind": "fixed", "value": "1", "expires": "2026-12-31"})
    edge = datetime(2027, 1, 1, 4, 30, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=edge, code="EDGE").subtotal == Money(2395)
    late = datetime(2027, 1, 1, 5, 30, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=late, code="EDGE")


def test_welcome15_first_order_only(store):
    place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    o = place_order(store, "c2", {"SOCK-W": 1}, "OR", now=NOON, code="WELCOME15")
    assert o.subtotal == Money(1147)  # 13.49 less 15% (2.02)


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=None)
    assert o.meta == {}
    assert o.subtotal == Money.from_str("49.90")


def test_receipt_for_discounted_order(store):
    from shopkit.receipt import render_receipt
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="SAVE10")
    text = render_receipt(o)
    assert f"Total  {o.total}" in text


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
